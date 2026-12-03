# -*- coding: utf-8 -*-
"""
Step 6 的真实数据统计：走势类型在多只股票、多个周期上的表现，两条级别路线的对照，并与 chan_v3 交叉核对。

    python examples/stats_step06.py                                   # cl_testdata 里全部股票
    python examples/stats_step06.py --codes 300418.SZ --freqs 5min,30min
    python examples/stats_step06.py --out docs/data/step06_stats.csv

每只股票每个周期一行（CSV），打印各周期中位数与合计。统计的内容：
    · 规模：中枢、走势类型（上涨、下跌、盘整）、趋势里有几个中枢、中枢组（扩张）的个数与大小；
    · 覆盖：线段落在趋势、中枢组、单独的盘整里的比例；
    · 趋势为什么结束、中枢为什么不在趋势里（NOTE_LABEL 的各项）；
    · 连接点（2007-05-21 答疑4）：收尾的趋势里起点、终点是段内极值的比例，不是时差多少（占趋势高度）；
    · 中枢的方向（L23 答疑25）：趋势里第一段与趋势同向的中枢、能往后挪一段的；
    · 标准分解里剩下的"盘整+盘整"（L38 第3段不允许，边角情形）；
    · 确认：已确认的比例、确认滞后（确认时它的终点之后又过了几段线段）、已确认后又变的（应为 0）；
    · 两条级别路线（只在 1 分钟行）：1 分钟图单图递归出的 5 分钟中枢 vs 5 分钟图直接划分的中枢——
      个数、时间重叠且区间重叠的比例（2007-07-11 答疑2：两个不同倍数的显微镜，"看的东西当然不一定一样"）；
    · 与 chan_v3：本图级别的走势类型个数、种类、分界点（原始K线序号）重合的比例
      （chan_v3 做法的线段，即 segment_extreme_endpoints=True，以及默认线段两种）。
"""
import argparse
import os
import statistics
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer, ChanConfig  # noqa: E402
from chanlun_oop.core.trend import NOTE_LABEL, PivotGroup  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler, clfree_dir  # noqa: E402

NOTES = [k for k in NOTE_LABEL if k != 'reverse']


def chan_v3():
    root = clfree_dir()
    if os.path.exists(os.path.join(root, 'chan_v3.py')):
        sys.path.append(root)
        import chan_v3 as cv
        return cv
    return None


def run(df, freq, config=None):
    """逐根喂K线，记录走势类型确认的时刻（确认时线段的段数 - 它的终点）。"""
    an = ChanAnalyzer(config, freq=freq)
    lag = []

    def on_trend(a, ev):
        for v in ev.confirmed:
            lag.append(len(a.segments) - v.end_at)
    an.on('trend_type', on_trend)
    t0 = time.time()
    an.feed_dataframe(df)
    return an, lag, time.time() - t0


def gap_of(t):
    """收尾的趋势：起点、终点离段内极值有多远（占趋势高度）。"""
    h = t.high - t.low
    if h <= 0:
        return 0.0, 0.0
    if t.kind.sign > 0:
        return (t.start.price - t.low) / h, (t.high - t.end.price) / h
    return (t.high - t.start.price) / h, (t.end.price - t.low) / h


def metrics(an, lag):
    S, P, T, G = an.segments, an.pivots, an.trend_types, an.pivot_groups
    n = max(1, len(S))
    trends = [t for t in T if t.is_trend]
    closed = [t for t in trends if t is not T[-1]]
    gaps = [gap_of(t) for t in closed]
    seg_trend = sum(t.segment_count for t in trends)
    seg_group = sum(t.segment_count for t in T if t.group is not None)
    notes = Counter(w for t in T for _, w in t.notes)
    ori = [o for t in trends for o in t.oriented()]
    D = an.decomposition()
    rr = sum(1 for a, b in zip(D, D[1:]) if not isinstance(a, PivotGroup) and not isinstance(b, PivotGroup)
             and not a.is_trend and not b.is_trend)
    bad = [max(g) for g in gaps if max(g) > 1e-9]
    row = {
        'segments': len(S), 'pivots': len(P), 'units': len(T),
        'ups': sum(1 for t in T if t.kind.value == 'up'), 'downs': sum(1 for t in T if t.kind.value == 'down'),
        'ranges': sum(1 for t in T if not t.is_trend),
        'trend_2pivots': sum(1 for t in trends if len(t.pivots) == 2),
        'trend_3plus': sum(1 for t in trends if len(t.pivots) >= 3),
        'groups': len(G), 'group_pivots_mean': statistics.mean([len(g.pivots) for g in G]) if G else 0,
        'groups_upgraded': sum(1 for g in G if g.upgraded),
        'groups_up_drift': sum(1 for g in G if g.drift == '上移'), 'groups_down_drift': sum(1 for g in G if g.drift == '下移'),
        'decomposition': len(D),
        'cover_trend': seg_trend / n, 'cover_group': seg_group / n,
        'cover_range': sum(t.segment_count for t in T if not t.is_trend and t.group is None) / n,
        'closed_trends': len(closed),
        'start_extreme': sum(1 for g in gaps if g[0] <= 1e-9), 'end_extreme': sum(1 for g in gaps if g[1] <= 1e-9),
        'both_extreme': sum(1 for g in gaps if max(g) <= 1e-9),
        'gap_median': statistics.median(bad) if bad else 0.0,
        'piv_in_trend': len(ori), 'piv_misoriented': sum(1 for o in ori if o.shifted or not o.ok),
        'piv_shift_ok': sum(1 for o in ori if o.shifted),
        'range_range': rr,
        'confirmed': sum(1 for t in T if t.is_confirmed),
        'lag_segments': statistics.median(lag) if lag else 0,
        'violations': an.trend_builder.counts['violations'],
    }
    for k in NOTES:
        row['note_' + k] = notes.get(k, 0)
    return row


def _tspan(p):
    return p.start.time, p.end.time


def match_share(A, B):
    """A 里有多少中枢，在 B 里能找到时间重叠、区间也重叠的中枢。"""
    if not A:
        return 0.0
    hit = 0
    for a in A:
        a0, a1 = _tspan(a)
        for b in B:
            b0, b1 = _tspan(b)
            if b0 <= a1 and a0 <= b1 and b.zd <= a.zg and a.zd <= b.zg:
                hit += 1
                break
    return hit / len(A)


def routes(an1, an5):
    """1 分钟图单图递归出的 5 分钟级别 vs 5 分钟图直接划分（2007-07-11 答疑2）。"""
    lv = an1.levels(2)
    if len(lv) < 2:
        return {'l2_pivots': 0, 'm5_pivots': len(an5.pivots)}
    l2 = lv[1]
    return {
        'l2_moves': len(l2.moves), 'l2_pivots': len(l2.pivots), 'm5_pivots': len(an5.pivots),
        'l2_trends': sum(1 for t in l2.trend_types if t.is_trend), 'm5_trends': sum(1 for t in an5.trend_types if t.is_trend),
        'l2_match': match_share(l2.pivots, an5.pivots), 'm5_match': match_share(an5.pivots, l2.pivots),
    }


def v3_compare(cv, df, freq, an_default, an_extreme):
    d = pd.DataFrame({'trade_time': df['time'].astype(str), 'high': df['high'].round(2), 'low': df['low'].round(2)})
    res = cv.analyze(d, freq=freq, max_levels=1)
    if not res.levels:
        return {'v3_units': 0}
    V = res.levels[0].trends
    kinds = Counter(t.kind for t in V)
    vb = {t.move.start.i for t in V} | {V[-1].move.end.i}

    def share(an):
        T = an.trend_types
        if not T:
            return 0.0, 0.0
        ob = {t.start.raw_index for t in T} | {T[-1].end.raw_index}
        return len(ob & vb) / len(ob), len(ob & vb) / len(vb)
    a, b = share(an_extreme)
    c, e = share(an_default)
    return {'v3_units': len(V), 'v3_trends': kinds.get('上涨趋势', 0) + kinds.get('下跌趋势', 0),
            'v3_ranges': kinds.get('盘整', 0), 'v3_unformed': kinds.get('未成形', 0),
            'ours_x_units': len(an_extreme.trend_types),
            'ours_x_trends': sum(1 for t in an_extreme.trend_types if t.is_trend),
            'bound_match_ours_x': a, 'bound_match_v3_x': b, 'bound_match_ours': c, 'bound_match_v3': e}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--freqs', default='1min,5min,30min,D')
    ap.add_argument('--out', default='')
    ap.add_argument('--no-v3', action='store_true')
    a = ap.parse_args()

    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    cv = None if a.no_v3 else chan_v3()
    freqs = a.freqs.split(',')
    rows = []
    for i, code in enumerate(codes, 1):
        df1 = src.get_bars(code, '1min')
        ans = {}
        for freq in freqs:
            df = Resampler.resample(df1, freq)
            an, lag, secs = run(df, freq)
            ans[freq] = an
            row = {'code': code, 'freq': freq, 'seconds': secs}
            row.update(metrics(an, lag))
            if cv is not None:
                anx, _, _ = run(df, freq, ChanConfig(segment_extreme_endpoints=True))
                row.update(v3_compare(cv, df, freq, an, anx))
            rows.append(row)
        if '1min' in ans:
            an5 = ans.get('5min') or ChanAnalyzer.from_dataframe(Resampler.resample(df1, '5min'), freq='5min')
            next(r for r in rows if r['code'] == code and r['freq'] == '1min').update(routes(ans['1min'], an5))
        print('[%d/%d] %s' % (i, len(codes), code), flush=True)
    out = pd.DataFrame(rows)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        out.to_csv(a.out, index=False, float_format='%.4f')
    pd.set_option('display.width', 220)
    pd.set_option('display.max_rows', 200)
    agg = out.drop(columns=['code']).groupby('freq', sort=False).median(numeric_only=True)
    print('\n各周期中位数（%d 只股票）：' % len(codes))
    print(agg.round(4).T.to_string())
    cols = [c for c in out.columns if c not in ('code', 'freq', 'seconds') and not c.startswith(('cover_', 'gap_',
                                                                                                  'lag_', 'bound_',
                                                                                                  'l2_match',
                                                                                                  'm5_match',
                                                                                                  'group_pivots'))]
    sums = out.groupby('freq', sort=False)[cols].sum()
    print('\n各周期合计：')
    print(sums.T.to_string())
    print('\n合计比例：')
    ratio = pd.DataFrame({
        'trends_per_unit': (sums['ups'] + sums['downs']) / sums['units'].clip(lower=1),
        'both_extreme': sums['both_extreme'] / sums['closed_trends'].clip(lower=1),
        'start_extreme': sums['start_extreme'] / sums['closed_trends'].clip(lower=1),
        'end_extreme': sums['end_extreme'] / sums['closed_trends'].clip(lower=1),
        'misoriented': sums['piv_misoriented'] / sums['piv_in_trend'].clip(lower=1),
        'confirmed': sums['confirmed'] / sums['units'].clip(lower=1),
    })
    print(ratio.round(4).to_string())
    print('\n覆盖（线段占比，中位数）：')
    print(out.groupby('freq', sort=False)[['cover_trend', 'cover_group', 'cover_range']].median().round(4).to_string())


if __name__ == '__main__':
    main()
