# -*- coding: utf-8 -*-
"""
Step 1、2 的真实数据统计：包含处理、分型在多只股票、多个周期上的表现，并与 chan_v3 交叉核对。

    python examples/stats_step01_02.py                       # cl_testdata 里全部股票
    python examples/stats_step01_02.py --codes 002440.SZ,001317.SZ --freqs 1min,30min,D
    python examples/stats_step01_02.py --limit 30 --out docs/data/step01_02_stats.csv

输出每只股票每个周期一行（CSV），并打印各周期的中位数汇总。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer, Direction, Inclusion, MergeAction  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler, clfree_dir  # noqa: E402


def chan_v3():
    root = clfree_dir()
    if os.path.exists(os.path.join(root, 'chan_v3.py')):
        sys.path.append(root)
        import chan_v3 as cv
        return cv
    return None


def analyze_one(df, freq, cv=None):
    t0 = time.time()
    an = ChanAnalyzer()
    inc = {Inclusion.NEW_INSIDE: 0, Inclusion.NEW_COVERS: 0}
    mdir = {Direction.UP: 0, Direction.DOWN: 0}
    an.on('bar', lambda a, r: (r.merge.action is MergeAction.MERGE) and (
        inc.__setitem__(r.merge.inclusion, inc[r.merge.inclusion] + 1),
        mdir.__setitem__(r.merge.direction, mdir[r.merge.direction] + 1)))
    an.feed_dataframe(df)
    secs = time.time() - t0

    raw, bars, fs = an.raw_bars, an.merged_bars, an.fractals
    groups = [b.raw_count for b in bars if b.is_merged]
    hidden = 0
    for f in fs:
        grp = raw[f.left.raw_start:f.right.raw_end + 1]
        if f.is_top and max(r.high for r in grp) > f.price:
            hidden += 1
        if f.is_bottom and min(r.low for r in grp) < f.price:
            hidden += 1
    gaps = [b.index - a.index for a, b in zip(fs, fs[1:])]
    row = {
        'freq': freq, 'raw': len(raw), 'merged': len(bars),
        'merge_ratio': (len(raw) - len(bars)) / len(raw),
        'merged_groups': len(groups), 'max_group': max(groups) if groups else 1,
        'mean_group': sum(groups) / len(groups) if groups else 1.0,
        'inside_share': inc[Inclusion.NEW_INSIDE] / max(1, sum(inc.values())),
        'up_merge_share': mdir[Direction.UP] / max(1, sum(mdir.values())),
        'fractals': len(fs), 'fractal_per_100_merged': 100.0 * len(fs) / len(bars),
        'with_inclusion': sum(f.has_inclusion for f in fs) / max(1, len(fs)),
        'strong': sum(f.strength.value == 'strong' for f in fs) / max(1, len(fs)),
        'hidden_extreme': hidden / max(1, len(fs)),
        'mean_gap': sum(gaps) / len(gaps) if gaps else 0.0,
        'seconds': secs,
    }
    if cv is not None:
        theirs = cv.merge_bars(df['high'].round(2).tolist(), df['low'].round(2).tolist())
        same_bars = len(theirs) == len(bars) and all(
            (a.high, a.low, a.high_raw, a.low_raw) == (b.high, b.low, b.hi_i, b.lo_i) for a, b in zip(bars, theirs))
        same_fx = [(f.index, 1 if f.is_top else -1) for f in fs] == cv.fractals(theirs)
        row['same_as_chan_v3'] = bool(same_bars and same_fx)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--freqs', default='1min,5min,30min,D')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--out', default='')
    a = ap.parse_args()

    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    if a.limit:
        codes = codes[:a.limit]
    cv = chan_v3()
    rows = []
    for i, code in enumerate(codes, 1):
        df1 = src.get_bars(code, '1min')
        for freq in a.freqs.split(','):
            r = analyze_one(Resampler.resample(df1, freq), freq, cv)
            r['code'] = code
            rows.append(r)
        print('[%d/%d] %s' % (i, len(codes), code))
    out = pd.DataFrame(rows)
    cols = ['code'] + [c for c in out.columns if c != 'code']
    out = out[cols]
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        out.to_csv(a.out, index=False, float_format='%.4f')
    pd.set_option('display.width', 200)
    agg = out.drop(columns=['code']).groupby('freq', sort=False).median(numeric_only=True)
    print('\n各周期中位数（%d 只股票）：' % len(codes))
    print(agg.round(3).T.to_string())
    if 'same_as_chan_v3' in out:
        print('\n与 chan_v3 逐根一致：%d / %d' % (out['same_as_chan_v3'].sum(), len(out)))


if __name__ == '__main__':
    main()
