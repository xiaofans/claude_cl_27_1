# -*- coding: utf-8 -*-
"""
全样本验证：新旧缠论引擎的定义检查、各级别粗细、耗时，以及（可选）与开源 chan.py 的独立对照。

    python cl_verify/cl_validate.py --engines new,old --workers 4
    python cl_verify/cl_validate.py --engines new --chanpy D:/src/chan.py     （可选：与开源 chan.py 对照）

默认读 clfree/cl_testdata/*.csv.gz（cl_fetch_testdata.py 下载的），结果写到 cl_verify/cl_validate_out/。

每只股票写一个 JSON（已存在则跳过，可断点续跑），汇总用 cl_validate_report.py。
--engines old 需要 ts_hx_finder_c1_cdb2（或其副本）可导入，且导入时不连数据库。
"""
import argparse
import bisect
import contextlib
import glob
import io
import json
import os
import sys
import threading
import time
import traceback
import warnings

warnings.filterwarnings('ignore')
import numpy as np        # noqa: E402
import pandas as pd       # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
sys.path.insert(0, PARENT)    # chan_engine_v2 / ts_hx_finder_c1_cdb2 / db 在上一级（clfree）
sys.path.insert(0, HERE)
from cl_audit import audit  # noqa: E402

OLD_MODULE = os.environ.get('CL_OLD_ENGINE', 'ts_hx_finder_c1_cdb2')


def load_bars(path):
    df = pd.read_csv(path)
    df = df[['trade_time', 'open', 'close', 'low', 'high']].dropna()
    return df.drop_duplicates('trade_time').sort_values('trade_time').reset_index(drop=True)


def _raw_vertices(P, out):
    """把各层端点映射回原始K线区间 [(raw_lo, raw_hi, price)]，用于和 chan.py 对齐"""
    D = P['datetime'].values.astype(int)
    st = np.r_[D[0], D[:-1] + 1]
    od = P['od'].values
    res = {'bi': [(int(st[x]), int(D[x]), float(P['high'].iat[x] if od[x] == 1 else P['low'].iat[x]))
                  for x in out.get('bi_v', [])]}
    for lv, L in out.items():
        if lv == 'bi_v' or not L:
            continue
        idx = [L[0]['start_index']] + [l['end_index'] for l in L[:-2]]
        px = [L[0]['start_price']] + [l['end_price'] for l in L[:-2]]
        res[lv] = [(int(st[i]), int(D[i]), float(p)) for i, p in zip(idx, px)]
    return res


def _match(ref, mine):
    los = [m[0] for m in mine]
    hit = 0
    for r, p in ref:
        k = bisect.bisect_right(los, r) - 1
        for kk in (k - 1, k, k + 1):
            if 0 <= kk < len(mine):
                lo, hi, mp = mine[kk]
                if lo <= r <= hi and abs(mp - p) < 1e-6:
                    hit += 1
                    break
    return hit


def _bi_pivots(engine, P, bi_v):
    od = P['od'].values
    px = [float(P['high'].iat[x] if od[x] == 1 else P['low'].iat[x]) for x in bi_v]
    lines = [[(bi_v[k], px[k]), (bi_v[k + 1], px[k + 1])] for k in range(len(bi_v) - 1)]
    with contextlib.redirect_stdout(io.StringIO()):
        piv, _ = engine.get_pivot(lines)
    return len(piv)


def eval_engine(name, bars):
    if name == 'new':
        import chan_engine_v2 as eng
        eng.PERSIST_DEFAULT = False      # 验证不写库
        eng.LEVEL_BASE = 'seg'          # 定义检查按“深度”做：L0=线段，L1=线段的线段 ...
        mf = None
    else:
        eng = __import__(OLD_MODULE)
        eng.create_day_record = lambda **k: None   # 旧引擎每次出信号都写 dayrecord2，验证时屏蔽
        from fastfx import make_fenxing_fast as mf   # 与原 make_fenxing 逐行一致、只是更快
    t0 = time.time()
    m, out, P = audit(eng, bars, make_fenxing=mf, levels=4)
    m['t_audit'] = round(time.time() - t0, 2)
    m['bi_pivots'] = _bi_pivots(eng, P, out.get('bi_v', [])) if name == 'new' else None
    if name == 'new':                   # 生产口径耗时：make_fenxing + 4 级 buy_sell（LEVEL_BASE='bi'）
        eng.LEVEL_BASE = 'bi'
        w = bars.copy(); w['datetime'] = w.index
        t0 = time.time()
        fx = eng.make_fenxing('X', 'd', w, '1min'); lines = []
        with contextlib.redirect_stdout(io.StringIO()):
            for lv in range(4):
                r = eng.buy_sell('X', 'd', fx.copy(), '1min', lv, lines)
                if r is None:
                    break
                lines = r[1]
        m['t_run4'] = round(time.time() - t0, 2)
        eng.LEVEL_BASE = 'seg'
    return m, _raw_vertices(P, out)


def eval_chanpy(chanpy_path, bars, fx_check):
    os.environ['CHANPY_PATH'] = chanpy_path
    import run_chanpy
    box = {}

    def work():
        try:
            box['r'] = run_chanpy.run(bars, {'bi_fx_check': fx_check})
        except Exception as e:  # pragma: no cover
            box['e'] = repr(e)
    sys.setrecursionlimit(1000000)
    threading.stack_size(512 * 1024 * 1024)
    th = threading.Thread(target=work)
    th.start(); th.join()
    threading.stack_size(0)
    if 'e' in box:
        raise RuntimeError(box['e'])
    return box['r']


def _ref_vertices(lst):
    L = [x for x in lst if x['sure']]
    if not L:
        return []
    return [(L[0]['s'], L[0]['sp'])] + [(x['e'], x['ep']) for x in L]


def _nonextreme(sub, segs):
    sv = _ref_vertices(sub) if sub and 'sure' in sub[0] else sub
    pos = {i: k for k, (i, p) in enumerate(sv)}
    bad = n = 0
    for s in segs:
        if not s['sure'] or s['s'] not in pos or s['e'] not in pos:
            continue
        n += 1
        a, b = pos[s['s']], pos[s['e']]
        inner = [p for _, p in sv[a:b + 1]]
        up = s['ep'] > s['sp']
        if up and (max(inner) > s['ep'] + 1e-9 or min(inner) < s['sp'] - 1e-9):
            bad += 1
        if (not up) and (min(inner) < s['ep'] - 1e-9 or max(inner) > s['sp'] + 1e-9):
            bad += 1
    return bad, n


def one(args):
    path, out_dir, engines, chanpy = args
    code = os.path.basename(path).replace('.csv.gz', '').replace('.csv', '')
    dst = os.path.join(out_dir, code + '.json')
    if os.path.exists(dst):
        return code, 'skip'
    res = {'code': code}
    try:
        bars = load_bars(path)
        res['bars'] = len(bars)
        verts = {}
        for e in engines:
            res[e], verts[e] = eval_engine(e, bars)
        if chanpy:
            for fxc in ('strict', 'loss'):
                t0 = time.time()
                r = eval_chanpy(chanpy, bars, fxc)
                c = {'t': round(time.time() - t0, 2)}
                for key, mk in (('bi', 'bi'), ('seg', 0), ('segseg', 1)):
                    R = _ref_vertices(r[key])
                    c[key + '_n'] = len(R)
                    for e in engines:
                        M = verts[e].get(mk, [])
                        c[f'{e}_{key}_n'] = len(M)
                        c[f'{e}_{key}_hit'] = _match(R, M)
                c['seg_nonextreme'], c['seg_checked'] = _nonextreme(r['bi'], r['seg'])
                c['segseg_nonextreme'], c['segseg_checked'] = _nonextreme(r['seg'], r['segseg'])
                res['chanpy_' + fxc] = c
        res['ok'] = True
    except Exception:
        res['ok'] = False
        res['error'] = traceback.format_exc()[-2000:]
    with open(dst + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    os.replace(dst + '.tmp', dst)
    return code, 'ok' if res['ok'] else 'error'


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(PARENT, 'cl_testdata'))
    ap.add_argument('--out', default=os.path.join(HERE, 'cl_validate_out'))
    ap.add_argument('--engines', default='new,old')
    ap.add_argument('--chanpy', default='')
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.data, '*.csv.gz')) + glob.glob(os.path.join(a.data, '[0-9]*.csv')))
    if a.limit:
        files = files[:a.limit]
    engines = [e for e in a.engines.split(',') if e]
    jobs = [(f, a.out, engines, a.chanpy) for f in files]
    t0 = time.time()
    if a.workers > 1:
        from multiprocessing import Pool
        with Pool(a.workers) as pool:
            for k, (code, st) in enumerate(pool.imap_unordered(one, jobs), 1):
                print(f'[{k}/{len(jobs)}] {code} {st} {time.time() - t0:.0f}s', flush=True)
    else:
        for k, j in enumerate(jobs, 1):
            code, st = one(j)
            print(f'[{k}/{len(jobs)}] {code} {st} {time.time() - t0:.0f}s', flush=True)
