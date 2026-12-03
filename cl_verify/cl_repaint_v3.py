# -*- coding: utf-8 -*-
"""
chan_v3 重绘测试：数据逐日增加，每天收盘时引擎给出的结论，到最后一天还在不在。

    python cl_verify/cl_repaint_v3.py --data cl_testdata --days 30 --out cl_repaint_v3_out --workers 2
    python cl_verify/cl_repaint_v3.py --report --out cl_repaint_v3_out

对每个级别统计这些结论（用 (时间, 价格) 或 (起点时间, ZD, ZG) 认定是不是同一个），看到最后一天还在不在：
    · confirmed ：当天新变成 confirmed 的走势类型端点（其后已有两段走势类型结束）；
    · ended     ：出现过的 ended 端点（最近完成的两段）；
    · 中枢       ：当天新出现在 confirmed 走势类型里的中枢；出现过的 ended 走势类型里的中枢。
最后一天往前留 5 个交易日，不让“刚出现、还没来得及被改”的结论虚增保留率。
"""
import argparse
import glob
import json
import os
import sys
import time
import warnings
from collections import defaultdict

warnings.filterwarnings('ignore')
import pandas as pd       # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import chan_v3 as cv      # noqa: E402

NAMES = ['1min', '5min', '30min', 'D']


def snapshot(df):
    res = cv.analyze(df)
    out = {}
    key = lambda t: (t.move.end.time, t.move.end.price)
    pkey = lambda p: (p.start.time, p.zd, p.zg)
    for lv in res.levels:
        conf = [t for t in lv.trends if t.state == 'confirmed']
        ended = [t for t in lv.trends if t.state == 'ended']
        out[lv.name] = {
            'conf': {key(t) for t in conf},
            'ended': {key(t) for t in ended},
            'ends': {key(t) for t in lv.trends},
            'piv': {pkey(p) for t in conf for p in t.pivots},
            'piv_ended': {pkey(p) for t in ended for p in t.pivots},
            'allpiv': {pkey(p) for t in lv.trends for p in t.pivots},
        }
    return out


def run_code(path, ndays):
    df = pd.read_csv(path)[['trade_time', 'open', 'close', 'low', 'high']]
    d = df['trade_time'].astype(str).str[:10]
    days = list(dict.fromkeys(d))
    end_of = {x: int(d[d == x].index[-1]) + 1 for x in days}
    final = snapshot(df)
    stat = {n: defaultdict(int) for n in NAMES}
    seen = defaultdict(set)
    prev = None
    for T in days[-ndays - 6:-5]:
        cur = snapshot(df.iloc[:end_of[T]])
        if prev is not None:
            for n, c in cur.items():
                if n not in final:
                    continue
                f = final[n]
                p = prev.get(n, defaultdict(set))
                for kind, ref in (('conf', 'ends'), ('ended', 'ends'), ('piv', 'allpiv'), ('piv_ended', 'allpiv')):
                    new = c[kind] - (p[kind] if kind in ('conf', 'piv') else set()) - seen[(n, kind)]
                    for x in new:
                        seen[(n, kind)].add(x)
                        stat[n][kind] += 1
                        stat[n][kind + '_kept'] += x in f[ref]
        prev = cur
    return {n: dict(v) for n, v in stat.items()}


def work(job):
    path, dst, ndays = job
    t0 = time.time()
    r = {'code': os.path.basename(path).split('.csv')[0], 'stat': run_code(path, ndays), 't': round(time.time() - t0, 1)}
    with open(dst, 'w') as f:
        json.dump(r, f)
    return r['code'], r['t']


def report(out_dir):
    R = [json.load(open(f)) for f in glob.glob(os.path.join(out_dir, '*.json'))]
    print(f'# chan_v3 重绘测试（{len(R)} 只股票，各自最后 30 个交易日逐日重算，与最后一天对比）')
    print('| 级别 | confirmed 端点保留 | ended 端点保留 | confirmed 里的中枢保留 | ended 里的中枢保留 |')
    print('|---|---|---|---|---|')
    for n in NAMES:
        s = defaultdict(int)
        for r in R:
            for k, v in r['stat'].get(n, {}).items():
                s[k] += v
        f = lambda a: f'{s[a + "_kept"]}/{s[a]} = {100 * s[a + "_kept"] / s[a]:.1f}%' if s[a] else '—'
        print(f'| {n} | {f("conf")} | {f("ended")} | {f("piv")} | {f("piv_ended")} |')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='cl_testdata')
    ap.add_argument('--days', type=int, default=30)
    ap.add_argument('--out', default='cl_repaint_v3_out')
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    if a.report:
        report(a.out)
        sys.exit(0)
    os.makedirs(a.out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.data, '*.csv.gz')))
    if a.limit:
        files = files[::max(1, len(files) // a.limit)][:a.limit]
    jobs = []
    for f in files:
        dst = os.path.join(a.out, os.path.basename(f).split('.csv')[0] + '.json')
        if not os.path.exists(dst):
            jobs.append((f, dst, a.days))
    t0 = time.time()
    if a.workers > 1:
        from multiprocessing import Pool
        with Pool(a.workers) as p:
            for k, (c, t) in enumerate(p.imap_unordered(work, jobs), 1):
                print(f'[{k}/{len(jobs)}] {c} {t}s {time.time() - t0:.0f}s', flush=True)
    else:
        for k, j in enumerate(jobs, 1):
            print(k, *work(j), flush=True)
