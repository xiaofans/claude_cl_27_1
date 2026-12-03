# -*- coding: utf-8 -*-
"""
Step 4 的真实数据统计：线段在多只股票、多个周期上的表现，并与 chan_v3 交叉核对。

    python examples/stats_step04.py                                   # cl_testdata 里全部股票
    python examples/stats_step04.py --codes 002440.SZ --freqs 30min,D
    python examples/stats_step04.py --out docs/data/step04_stats.csv

每只股票每个周期一行（CSV），打印各周期中位数与合计。统计的内容：
    · 线段的规模：段数、每段几笔、几根合并K线；
    · 怎样结束：第一种情况、第二种情况（其中两段同时确认的）；
    · 当下过程：暂定的结束被推翻（L71 第7段）、起点被越过而继续（L78 第16段）、第一段重来；
    · 确认：已确认的比例、确认滞后（确认时它后面还有几笔、几段）、已确认后又变的（应为 0）；
      两种对照规则——"后面已有两段结束"、"后一段成立就算（不等笔确认）"——判为确定后又变的次数；
    · 与 chan_v3：segment_extreme_endpoints=True 时逐点一致的序列数；默认模式与 v3 的端点差异。
"""
import argparse
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer, ChanConfig, EndCase  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler, clfree_dir  # noqa: E402


def chan_v3():
    root = clfree_dir()
    if os.path.exists(os.path.join(root, 'chan_v3.py')):
        sys.path.append(root)
        import chan_v3 as cv
        return cv
    return None


def key(s):
    return s.start_at, s.end_at, s.start.raw_index, s.end.raw_index, s.start.price, s.end.price


def points(S):
    return [(S[0].start.raw_index, S[0].start.price)] + [(s.end.raw_index, s.end.price) for s in S] if S else []


def run(df, extreme=False):
    """逐根喂K线，顺带记录三种"确定"的时刻：
        conf    SegmentStatus.CONFIRMED（后一段成立 + 依据的笔已确认，L78 第18段）
        naive   对照规则：它后面已有两段结束
        fixed   对照规则：后一段一成立就算（划分过程里的"固定"，不等笔确认）"""
    an = ChanAnalyzer(ChanConfig(segment_extreme_endpoints=extreme))
    conf, lag_s, lag_g, naive, fixed = {}, [], [], {}, {}

    def on_seg(a, ev):
        S = a.segments
        nst = len(a.strokes)
        for v in ev.confirmed:
            s = v.segment
            conf[s.index] = key(s)
            lag_s.append(nst - s.end_at)
            lag_g.append(len(S) - 1 - s.index)
        for s in S[max(0, len(S) - 6):len(S) - 3]:
            naive.setdefault(s.index, key(s))
        st = a.segment_builder._st
        for s in S[max(0, st.fixed - 3):st.fixed]:
            fixed.setdefault(s.index, key(s))
    an.on('segment', on_seg)
    t0 = time.time()
    an.feed_dataframe(df)
    return an, conf, lag_s, lag_g, naive, fixed, time.time() - t0


def changed(S, snaps):
    return sum(1 for i, k in snaps.items() if i >= len(S) or key(S[i]) != k)


def metrics(an, conf, lag_s, lag_g, naive, fixed):
    S = an.segments
    done = [s for s in S if not s.is_open]
    st = an.segment_builder.stats
    bars = [s.end.index - s.start.index for s in done]
    c1, c2, c2n = (sum(1 for s in done if s.case is c) for c in (EndCase.CASE1, EndCase.CASE2, EndCase.CASE2_NEXT))
    events = st['end_case1'] + st['end_case2'] + st['end_case2_next']   # 结束判定的次数，含后来被推翻的
    return {
        'strokes': len(an.strokes), 'segments': len(S), 'ended': len(done),
        'strokes_per_segment': statistics.mean(s.stroke_count for s in done) if done else 0,
        'bars_per_segment': statistics.mean(bars) if bars else 0,
        'case1': c1, 'case2': c2, 'case2_next': c2n,                     # 最终各段的结束情况
        'case1_share': c1 / max(1, len(done)), 'case2_share': (c2 + c2n) / max(1, len(done)),
        'end_events': events, 'revoke_share': st['revoke'] / max(1, events),
        'revoke': st['revoke'], 'kept': st['kept'], 'kept_start': st['kept_start'], 'restart': st['restart'],
        'start_not_extreme': sum(not s.start_is_extreme for s in S[1:]),
        'confirmed': sum(s.is_confirmed for s in S), 'confirmed_share': sum(s.is_confirmed for s in S) / max(1, len(S)),
        'lag_strokes': statistics.median(lag_s) if lag_s else 0, 'lag_segments': statistics.median(lag_g) if lag_g else 0,
        'confirmed_changed': changed(S, conf), 'violations': an.segment_builder.counts['violations'],
        'naive_checked': len(naive), 'naive_changed': changed(S, naive),
        'fixed_checked': len(fixed), 'fixed_changed': changed(S, fixed),
    }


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
            an, conf, lag_s, lag_g, naive, fixed, secs = run(df)
            row = {'code': code, 'freq': freq, 'seconds': secs}
            row.update(metrics(an, conf, lag_s, lag_g, naive, fixed))
            v3m = run(df, extreme=True)[0]
            ours, v3pts = set(points(an.segments)), set(points(v3m.segments))
            row['v3mode_segments'] = len(v3m.segments)
            row['diff_points'] = len(ours ^ v3pts)
            row['diff_share'] = len(ours ^ v3pts) / max(1, len(ours | v3pts))
            if cv is not None:
                bars = cv.merge_bars(df['high'].round(2).tolist(), df['low'].round(2).tolist())
                vp = cv.build_strokes(bars, df['time'].astype(str).tolist())
                ref = [(p.i, p.price) for p in cv.upper_points(vp, cv.segment_can_end, cv.segment_ends)]
                row['v3mode_same_as_chan_v3'] = points(v3m.segments) == ref
                row['default_same_as_chan_v3'] = points(an.segments) == ref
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
    cols = ['segments', 'ended', 'case1', 'case2', 'case2_next', 'end_events', 'revoke', 'kept', 'kept_start',
            'restart', 'start_not_extreme', 'confirmed', 'confirmed_changed', 'violations', 'naive_checked',
            'naive_changed', 'fixed_checked', 'fixed_changed', 'v3mode_segments', 'diff_points']
    sums = out.groupby('freq', sort=False)[cols].sum()
    print('\n各周期合计：')
    print(sums.T.to_string())
    print('\n合计比例：第二种情况占已结束的段 / 其中同时确认下一段的 / 暂定的结束被推翻占结束判定 / 起点不是极值占线段')
    print(pd.DataFrame({'case2': (sums['case2'] + sums['case2_next']) / sums['ended'],
                        'joint': sums['case2_next'] / sums['case2'].clip(lower=1),
                        'revoke': sums['revoke'] / sums['end_events'],
                        'start_not_extreme': sums['start_not_extreme'] / sums['segments']}).round(4).to_string())
    print('\n对照规则判为确定、后来又变的比例：后面已有两段结束 / 后一段成立就算')
    print(pd.DataFrame({'naive': sums['naive_changed'] / sums['naive_checked'],
                        'fixed': sums['fixed_changed'] / sums['fixed_checked']}).round(5).to_string())
    if 'v3mode_same_as_chan_v3' in out:
        print('\nsegment_extreme_endpoints=True 与 chan_v3 逐点一致：%d / %d；默认模式与 chan_v3 完全一致的序列：%d / %d' % (
            out['v3mode_same_as_chan_v3'].sum(), len(out), out['default_same_as_chan_v3'].sum(), len(out)))


if __name__ == '__main__':
    main()
