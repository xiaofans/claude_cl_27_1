# -*- coding: utf-8 -*-
"""
重绘（未来函数）测试：同一起点、逐日扩展数据，每天收盘时引擎声称“已完成”的端点，到最后一天是否还在。

    python cl_verify/cl_repaint.py --codes 001317.SZ,600036.SH,002466.SZ,300308.SZ,688105.SH,603228.SH --bars 30000 --days 30

已完成端点：各级别 lines 去掉最后两条（未完成段 + 尾段）后的端点 (结束时间, 价格)。
只统计每天最近 10 个交易日内结束的端点（交易信号真正用到的部分）。
级别按名称对齐：1min / 5min / 30min（旧引擎第 0/1/2 级；新引擎 LEVEL_BASE='bi' 的第 0/1/2 级）。
"""
import argparse
import contextlib
import io
import json
import os
import sys
import time
import warnings

warnings.filterwarnings('ignore')
import pandas as pd  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)    # chan_engine_v2 / ts_hx_finder_c1_cdb2 / db 在上一级（clfree）
sys.path.insert(0, HERE)
OLD_MODULE = os.environ.get('CL_OLD_ENGINE', 'ts_hx_finder_c1_cdb2')
NAMES = ['1min', '5min', '30min']
EXCLUDE = int(os.environ.get('CL_REPAINT_EXCLUDE', '2'))   # 去掉末尾几条（默认 2：未完成段 + 尾段）


def endpoints(engine, mf, bars):
    w = bars[['trade_time', 'open', 'close', 'low', 'high']].reset_index(drop=True).copy()
    w['datetime'] = w.index
    out = []
    lines = []
    with contextlib.redirect_stdout(io.StringIO()):
        fx = mf('X', 'd', w, '1min')
        for lv in range(3):
            r = engine.buy_sell('X', 'd', fx.copy(), '1min', lv, lines)
            if r is None:
                out.append([])
                continue
            lines = r[1]
            out.append([(l['end_time'], round(float(l['end_price']), 2)) for l in lines[:-EXCLUDE]])
    return out


def run_code(path, engine_name, nbars, ndays):
    bars = pd.read_csv(path)[['trade_time', 'open', 'close', 'low', 'high']].iloc[-nbars:].reset_index(drop=True)
    if engine_name == 'new':
        import chan_engine_v2 as eng
        eng.PERSIST_DEFAULT = False      # 验证不写库
        eng.LEVEL_BASE = 'bi'
        mf = eng.make_fenxing
    else:
        eng = __import__(OLD_MODULE)
        eng.create_day_record = lambda **k: None   # 旧引擎每次出信号都写 dayrecord2，验证时屏蔽
        from fastfx import make_fenxing_fast as mf
    d = bars['trade_time'].str[:10]
    days = list(dict.fromkeys(d))
    end_of = {x: int(d[d == x].index[-1]) + 1 for x in days}
    t0 = time.time()
    final = endpoints(eng, mf, bars)
    fs = [set(x) for x in final]
    stat = {n: [0, 0] for n in NAMES}
    last = {n: [0, 0] for n in NAMES}
    for T in days[-ndays - 5:-5]:
        V = endpoints(eng, mf, bars.iloc[:end_of[T]])
        lo_d = days[days.index(T) - 10]
        for lv, n in enumerate(NAMES):
            cand = [x for x in V[lv] if lo_d <= str(x[0])[:10] <= T]
            stat[n][0] += len(cand)
            stat[n][1] += sum(1 for x in cand if x in fs[lv])
            if cand:
                last[n][0] += 1
                last[n][1] += int(cand[-1] in fs[lv])
    return {'stat': stat, 'last': last, 't': round(time.time() - t0, 1)}


def work(job):
    c, e, dst, data, nbars, ndays = job
    r = run_code(os.path.join(data, c + '.csv.gz'), e, nbars, ndays)
    r.update({'code': c, 'engine': e})
    with open(dst, 'w') as f:
        json.dump(r, f)
    return c, e, r['t']


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(PARENT, 'cl_testdata'))
    ap.add_argument('--codes', required=True)
    ap.add_argument('--engines', default='new,old')
    ap.add_argument('--bars', type=int, default=30000)
    ap.add_argument('--days', type=int, default=30)
    ap.add_argument('--out', default=os.path.join(HERE, 'cl_repaint_out'))
    ap.add_argument('--workers', type=int, default=2)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    jobs = []
    for c in a.codes.split(','):
        for e in a.engines.split(','):
            dst = os.path.join(a.out, f'{c}_{e}.json')
            if not os.path.exists(dst):
                jobs.append((c, e, dst, a.data, a.bars, a.days))

    if a.workers > 1:
        from multiprocessing import Pool
        with Pool(a.workers) as p:
            for c, e, t in p.imap_unordered(work, jobs):
                print(c, e, 'done', t, flush=True)
    else:
        for j in jobs:
            print(*work(j), flush=True)
