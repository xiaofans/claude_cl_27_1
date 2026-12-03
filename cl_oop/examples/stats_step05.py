# -*- coding: utf-8 -*-
"""
Step 5 的真实数据统计：中枢在多只股票、多个周期上的表现，并与 chan_v3 交叉核对。

    python examples/stats_step05.py                                   # cl_testdata 里全部股票
    python examples/stats_step05.py --codes 002440.SZ --freqs 30min,D
    python examples/stats_step05.py --out docs/data/step05_stats.csv

每只股票每个周期一行（CSV），打印各周期中位数与合计。统计的内容：
    · 规模：线段数、中枢数、每个中枢震荡几段、延伸段数的分布、9 段升级（L33）；
    · 第三类买卖点（L20）：买点、卖点；按 L61 至少 5 段、被排除的"4 段"情形；按 L61 重新组合的中枢；
    · 前后两个中枢的关系（L20 中心定理二）：上涨、下跌、扩张；
    · 确认：数据末尾已确认的比例；区间确认、中枢确认的滞后（在形成中枢的第三段之后又过了几段线段）；
      已确认后又变的（应为 0）；第三类买卖点"已结束"之后又被改动的比例（对照：回测若不等确认会碰到的）；
    · 与 chan_v3：find_pivots 逐个一致的序列数（不重新组合、不要求前三段完成，chan_v3 做法的线段）；
      chan_v3 的 third_point 与本实现第三类买卖点的数量；
    · 笔的类中枢（L64、L66 答疑）：数量、第三类买卖点。
"""
import argparse
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer, ChanConfig, PivotRelation, PivotStatus  # noqa: E402
from chanlun_oop.core.pivot import scan_pivots  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler, clfree_dir  # noqa: E402


def chan_v3():
    root = clfree_dir()
    if os.path.exists(os.path.join(root, 'chan_v3.py')):
        sys.path.append(root)
        import chan_v3 as cv
        return cv
    return None


def key(p):
    t = p.third
    return (p.first, p.stop, p.zg, p.zd, p.back, None if t is None else (t.kind, t.price))


def run(df):
    """逐根喂K线，记录确认的时刻和"已结束"的第三类买卖点后来是否被改动。"""
    an = ChanAnalyzer(ChanConfig(stroke_pivots=True))
    conf, zconf, ended3, lag_z, lag_c = {}, {}, {}, [], []

    def on_pivot(a, ev):
        nseg = len(a.segments)
        for v in ev.zone_confirmed:
            p = v.pivot
            zconf.setdefault(p.index, (p.first, p.zg, p.zd))
            lag_z.append(nseg - 1 - (p.first + 2))
        for v in ev.confirmed:
            p = v.pivot
            conf.setdefault(p.index, key(p))
            lag_c.append(nseg - 1 - (p.first + 2))
        for v in ev.ended:
            if v.third is not None:
                ended3.setdefault(v.index, key(v.pivot))
    an.on('pivot', on_pivot)
    t0 = time.time()
    an.feed_dataframe(df)
    return an, conf, zconf, ended3, lag_z, lag_c, time.time() - t0


def changed(P, snaps, fn):
    return sum(1 for i, k in snaps.items() if i >= len(P) or fn(P[i]) != k)


def metrics(an, conf, zconf, ended3, lag_z, lag_c):
    P, S, Q = an.pivots, an.segments, an.stroke_pivots
    counts = [p.count for p in P]
    rel = [p.relation for p in P[1:]]
    third = [p for p in P if p.third is not None and not p.third.is_candidate]
    four = [p for p in P if p.back_move is not None and not p.has_leave]
    return {
        'segments': len(S), 'pivots': len(P), 'pivots_per_100_segments': 100.0 * len(P) / max(1, len(S)),
        'swings_mean': statistics.mean(counts) if counts else 0, 'swings_median': statistics.median(counts) if counts else 0,
        'no_extension_share': sum(1 for c in counts if c == 3) / max(1, len(P)),
        'upgraded': sum(1 for p in P if p.upgraded), 'upgraded_share': sum(1 for p in P if p.upgraded) / max(1, len(P)),
        'third_buy': sum(1 for p in third if p.third.kind > 0), 'third_sell': sum(1 for p in third if p.third.kind < 0),
        'four_moves_no_third': len(four), 'regrouped': sum(1 for p in P if p.regrouped),
        'rel_up': sum(1 for r in rel if r is PivotRelation.UP), 'rel_down': sum(1 for r in rel if r is PivotRelation.DOWN),
        'rel_expand': sum(1 for r in rel if r is PivotRelation.EXPAND),
        'regrouped_expand': sum(1 for p in P if p.regrouped and p.relation is PivotRelation.EXPAND),
        'confirmed': sum(1 for p in P if p.is_confirmed),
        'ended_or_confirmed': sum(1 for p in P if p.status is not PivotStatus.EXTENDING),
        'lag_zone_segments': statistics.median(lag_z) if lag_z else 0,
        'lag_confirm_segments': statistics.median(lag_c) if lag_c else 0,
        'confirmed_changed': changed(P, conf, key), 'zone_changed': changed(P, zconf, lambda p: (p.first, p.zg, p.zd)),
        'ended3_checked': len(ended3), 'ended3_changed': changed(P, ended3, key),
        'violations': an.pivot_detector.counts['violations'],
        'strokes': len(an.strokes), 'stroke_pivots': len(Q),
        'stroke_third': sum(1 for p in Q if p.third is not None and not p.third.is_candidate),
        'stroke_upgraded': sum(1 for p in Q if p.upgraded),
    }


def v3_compare(cv, df):
    """chan_v3 做法的线段上：本实现不重新组合、不要求前三段完成时与 find_pivots 逐个比对；third_point 的数量。"""
    v3an = ChanAnalyzer(ChanConfig(segment_extreme_endpoints=True))
    v3an.feed_dataframe(df)
    S = v3an.segments
    ours = [(p.first, p.stop - p.first, p.zg, p.zd, p.left) for p in scan_pivots(S, completed=False, regroup=False)]
    bars = cv.merge_bars(df['high'].round(2).tolist(), df['low'].round(2).tolist())
    pts = cv.upper_points(cv.build_strokes(bars, df['time'].astype(str).tolist()), cv.segment_can_end, cv.segment_ends)
    moves = [cv.Move(a, b) for a, b in zip(pts, pts[1:])]
    vp = cv.find_pivots(moves)
    theirs = [(p.first, len(p.parts), p.zg, p.zd, p.left) for p in vp]
    v3_third = sum(1 for p in vp if cv.third_point(p, moves, final=True) is not None)
    return ours == theirs, v3_third, sum(1 for p in v3an.pivots if p.third is not None and not p.third.is_candidate)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--freqs', default='1min,5min,30min,D')
    ap.add_argument('--out', default='')
    a = ap.parse_args()

    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    cv = chan_v3()
    rows = []
    for i, code in enumerate(codes, 1):
        df1 = src.get_bars(code, '1min')
        for freq in a.freqs.split(','):
            df = Resampler.resample(df1, freq)
            an, conf, zconf, ended3, lag_z, lag_c, secs = run(df)
            row = {'code': code, 'freq': freq, 'seconds': secs}
            row.update(metrics(an, conf, zconf, ended3, lag_z, lag_c))
            if cv is not None:
                same, v3_third, ours_v3mode_third = v3_compare(cv, df)
                row.update({'same_as_chan_v3': same, 'v3_third': v3_third, 'ours_third_v3_segments': ours_v3mode_third})
            rows.append(row)
        print('[%d/%d] %s' % (i, len(codes), code), flush=True)
    out = pd.DataFrame(rows)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        out.to_csv(a.out, index=False, float_format='%.4f')
    pd.set_option('display.width', 220)
    agg = out.drop(columns=['code']).groupby('freq', sort=False).median(numeric_only=True)
    print('\n各周期中位数（%d 只股票）：' % len(codes))
    print(agg.round(4).T.to_string())
    cols = ['segments', 'pivots', 'upgraded', 'third_buy', 'third_sell', 'four_moves_no_third', 'regrouped',
            'rel_up', 'rel_down', 'rel_expand', 'regrouped_expand', 'confirmed', 'ended_or_confirmed',
            'confirmed_changed', 'zone_changed', 'ended3_checked', 'ended3_changed', 'violations', 'strokes',
            'stroke_pivots', 'stroke_third', 'stroke_upgraded']
    if 'v3_third' in out:
        cols += ['v3_third', 'ours_third_v3_segments']
    sums = out.groupby('freq', sort=False)[cols].sum()
    print('\n各周期合计：')
    print(sums.T.to_string())
    rel = sums['rel_up'] + sums['rel_down'] + sums['rel_expand']
    print('\n合计比例：')
    print(pd.DataFrame({
        'upgraded': sums['upgraded'] / sums['pivots'],
        'third_per_pivot': (sums['third_buy'] + sums['third_sell']) / sums['pivots'],
        'four_moves': sums['four_moves_no_third'] / sums['pivots'],
        'regrouped': sums['regrouped'] / sums['pivots'],
        'up': sums['rel_up'] / rel, 'down': sums['rel_down'] / rel, 'expand': sums['rel_expand'] / rel,
        'confirmed': sums['confirmed'] / sums['pivots'],
        'ended3_changed': sums['ended3_changed'] / sums['ended3_checked'].clip(lower=1),
        'stroke_pivots_per_pivot': sums['stroke_pivots'] / sums['pivots'].clip(lower=1),
    }).round(4).to_string())
    if 'same_as_chan_v3' in out:
        print('\nfind_pivots 逐个一致（不重新组合、不要求前三段完成）：%d / %d' % (out['same_as_chan_v3'].sum(), len(out)))


if __name__ == '__main__':
    main()
