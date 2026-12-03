# -*- coding: utf-8 -*-
"""
日线三买 + 次级别一买：逐时点（walk-forward）跑缠论引擎，记下每个时点“当下”能看到的结构和信号。

- 判断时点：回测期内每个交易日收盘（15:00）；某只股票最近 ACTIVE_DAYS 个交易日内出现过“日线三买 + 次级别
  至少两个依次抬高的中枢”（S2，比筛选的“恰好两个”宽一点），当天再加 10:30、11:30、14:00 三个盘中时点
  （找次级别一买、管理持仓要更及时）。
- 每个时点只用该时点以前最新的 28.8 万根 1 分钟线（b3_strategy.WINDOW），和每天筛选时完全一样，没有未来数据。
- 结果写 cl_strategy/out/rec2/<代码>.jsonl.gz，一行一个时点；已完成的股票跳过，可以随时停、再接着跑。
- 多进程：每个进程一只股票（纯计算，不连 tushare、不写数据库）。进度写 cl_strategy/out/_walk_log.txt。

用法（在 clfree 目录）：python cl_strategy/b3_walk.py [进程数] [--reverse]
"""
import gzip
import json
import multiprocessing as mp
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(1, ROOT)

DATA = os.path.join(HERE, 'data')
OUT = os.path.join(HERE, 'out')
REC = os.path.join(OUT, 'rec2')
START_DAY = 20230103
END_DAY = 20261030
ACTIVE_DAYS = 30
INTRADAY = (1030, 1130, 1400)
# 你的电脑按样本顺序从前往后算，云端从后往前同时算；某只股票如果在 rec2 里已有结果或“.claimed”占位文件
# （另一边正在算），就跳过。两边碰头时全部算完，结果合并在 rec2 里。


STOP_AFTER = float(os.environ.get('B3_STOP_AFTER', '0'))   # 时间戳；0 = 不限


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    print(line, flush=True)
    with open(os.path.join(OUT, '_walk_log.txt'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def day_points(st):
    """[(交易日, [盘中各时点的 end], 收盘的 end)]，end = 该时点最后一根 K 线的下标 + 1。"""
    import numpy as np
    days = st.day
    cut = np.flatnonzero(np.diff(days)) + 1
    starts = np.concatenate(([0], cut))
    ends = np.concatenate((cut, [len(days)]))
    hm = st.t % 10000
    out = []
    for a, b in zip(starts.tolist(), ends.tolist()):
        d = int(days[a])
        if d < START_DAY or d > END_DAY:
            continue
        intra = []
        for x in INTRADAY:
            k = int(np.searchsorted(hm[a:b], x, side='right'))   # 该时刻（含）以前的最后一根
            if 0 < k < b - a:
                intra.append(a + k)
        out.append((d, intra, b))
    return out


def run_stock(code):
    import b3_strategy as B
    path = os.path.join(REC, code + '.jsonl.gz')
    if os.path.exists(path) or os.path.exists(path + '.claimed'):
        return code, 'skip', 0, 0, 0.0
    if STOP_AFTER and time.time() > STOP_AFTER:        # 到点不再开新股票（已在算的照常算完）
        return code, 'later', 0, 0, 0.0
    t0 = time.time()
    st = B.Stock(code, os.path.join(DATA, code + '.npz'))
    pts = day_points(st)
    last_s = -10 ** 9
    n_eval = n_s = 0
    tmp = path + '.tmp'
    with gzip.open(tmp, 'wt', encoding='utf-8') as f:
        for di, (d, intra, close_end) in enumerate(pts):
            ends = (intra if di - last_s <= ACTIVE_DAYS else []) + [close_end]
            for e in ends:
                r = B.evaluate(st, e)
                r['k'] = 'c' if e == close_end else 'i'
                f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
                n_eval += 1
                if r.get('S'):
                    n_s += 1
                if r.get('S') or r.get('S1') or r.get('S2'):
                    last_s = di
    os.replace(tmp, path)
    return code, 'ok', n_eval, n_s, time.time() - t0


def main():
    os.makedirs(REC, exist_ok=True)
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    workers = int(args[0]) if args else default_workers()
    import pandas as pd
    codes = pd.read_csv(os.path.join(DATA, '_sample.csv'), dtype=str)['ts_code'].tolist()
    codes = [c for c in codes if os.path.exists(os.path.join(DATA, c + '.npz'))]
    if '--reverse' in sys.argv:
        codes = codes[::-1]
    todo = [c for c in codes if not os.path.exists(os.path.join(REC, c + '.jsonl.gz'))]
    log('开始：%d 只股票，未完成 %d 只，%d 个进程' % (len(codes), len(todo), workers))
    t0 = time.time()
    done = 0
    with mp.Pool(workers) as p:
        for res in p.imap_unordered(_safe_run, todo):
            done += 1
            code, status, n_eval, n_s, el = res
            eta = (time.time() - t0) / done * (len(todo) - done) / 60
            log('[%d/%d] %s %s：%d 个时点，S 出现 %d 次，用时 %.1f 分钟（预计还要 %.0f 分钟）'
                % (done, len(todo), code, status, n_eval, n_s, el / 60, eta))
    log('全部完成，用时 %.1f 分钟' % ((time.time() - t0) / 60))


def free_memory_gb():
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        pass
    if os.name == 'nt':
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            log('内存：共 %.1f GB，空闲 %.1f GB' % (m.ullTotalPhys / 2 ** 30, m.ullAvailPhys / 2 ** 30))
            return m.ullAvailPhys / 2 ** 30
    return None


def default_workers():
    """CPU 留 4 个线程给你用；每个进程峰值约 300MB 内存，最多用掉当前空闲内存的 60%。"""
    n = max(1, min(14, (os.cpu_count() or 4) - 4))
    free_gb = free_memory_gb()
    if free_gb is None:
        return min(n, 8)
    return max(1, min(n, int(free_gb * 0.6 / 0.3)))


def _safe_run(code):
    try:
        return run_stock(code)
    except Exception:
        return code, '失败：' + traceback.format_exc().splitlines()[-1], 0, 0, 0.0


if __name__ == '__main__':
    main()
