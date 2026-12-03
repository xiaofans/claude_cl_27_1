# -*- coding: utf-8 -*-
"""
Step 7 的真实数据统计：背驰在多只股票、多个周期上的表现。

    python examples/stats_step07.py                                   # cl_testdata 里全部股票，1 / 5 / 30 分钟
    python examples/stats_step07.py --codes 300418.SZ --freqs 5min
    python examples/stats_step07.py --out docs/data/step07_stats.csv

每只股票每个周期一行（CSV），打印各周期的合计与比例。统计的内容：
    · 规模：中枢的离开（记录）有多少、能比较的（有同向的进入段，L24 第5段）多少；
    · 结束时的状态：还没创新高（L61 第6段）/ 背驰段（L27 第3段）/ 不成立（L61 第5段）；出现过背驰段的；
      趋势背驰（L37 第3–5段）与盘整背驰；背驰段里黄白线、面积两样都弱的、只有一样弱的；
    · 结局（这次离开之后）：回到中枢（L24 第13段）/ 扩张——只碰到 GG（L29 第5段）、回到区间、穿过 / 延伸（L43 第6段）；
      按结束时的状态分开数，这是检验"背驰之后要回拉"的地方：背驰段之后延伸的比例应当明显低于不成立的；
    · 区间套：背驰段里，c 里面的线段层、笔层也是背驰段的（L61 第7段）；中枢层不成立、里层成立的（小级别背驰，L43 第8段）；
    · 走势类型的转折点（Step 6 各段的终点）：有多少正好是某次离开的 c 的终点，那时是不是背驰段（L43 第2段"转折必然
      由背驰导致，但背驰导致的转折并不一定是同一级别的"）；
    · 与专题 1（topics/two_pivot_trend.py 的一卖一买）对照，与 chan_engine_v2 的"斜率力度"（价格涨跌幅 ÷ 时间）对照。
"""
import argparse
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pandas as pd  # noqa: E402

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.core.divergence import DivOutcome, DivState  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler  # noqa: E402

OUT = ('returned', 'expanded_gg', 'expanded_zone', 'expanded_through', 'extended', 'reversed', 'revised', 'pending')


def outcome_key(r):
    if r.outcome is None:
        return 'pending'
    if r.outcome is DivOutcome.EXPANDED:
        return 'expanded_' + (r.depth or 'gg')
    return r.outcome.value


def slope(leg):
    """chan_engine_v2 的 seg_force 的意思：涨跌幅 ÷ 时间（原始K线根数）。"""
    a, b = leg.start, leg.end
    n = max(1, b.raw_index - a.raw_index)
    return abs(b.price / a.price - 1.0) / n if a.price else 0.0


def run(df, freq, with_topic=False):
    an = ChanAnalyzer(freq=freq)
    tr = None
    if with_topic:
        from chanlun_oop.topics.two_pivot_trend import TrendTracker
        tr = TrendTracker(an)
    t0 = time.time()
    an.feed_dataframe(df)
    return an, tr, time.time() - t0


def metrics(an, tr=None):
    R = an.divergences
    comp = [r for r in R if r.comparable]
    row = {'segments': len(an.segments), 'pivots': len(an.pivots), 'leaves': len(R), 'comparable': len(comp),
           'macd': an.div_macd.label}
    st = Counter(r.state.value for r in comp)
    for s in ('watch', 'candidate', 'denied'):
        row['final_' + s] = st.get(s, 0)
    row['ever_candidate'] = sum(1 for r in comp if r.was_candidate)
    row['trend_candidates'] = sum(1 for r in comp if ('trend', 'candidate') in r.kinds)
    row['trend_context'] = sum(1 for r in comp if r.last.trend)
    cand = [r for r in comp if r.state is DivState.CANDIDATE]
    row['cand_grade2'] = sum(1 for r in cand if r.last.grade == 2)
    row['cand_dif_only'] = sum(1 for r in cand if r.last.weaker[:2] == (True, False))
    row['cand_area_only'] = sum(1 for r in cand if r.last.weaker[:2] == (False, True))
    for s in ('watch', 'candidate', 'denied'):
        oc = Counter(outcome_key(r) for r in comp if r.state.value == s)
        for k in OUT:
            row['%s_%s' % (s, k)] = oc.get(k, 0)
    oc = Counter(outcome_key(r) for r in R if not r.comparable)
    for k in OUT:
        row['nc_%s' % k] = oc.get(k, 0)
    # 区间套
    row['cand_l1'] = sum(1 for r in cand if any(c.layer == 1 and c.is_candidate for c in r.nested))
    row['cand_l2'] = sum(1 for r in cand if any(c.layer == 2 and c.is_candidate for c in r.nested))
    row['cand_has_l1'] = sum(1 for r in cand if any(c.layer == 1 for c in r.nested))
    small = [r for r in comp if r.state is DivState.DENIED and any(c.is_candidate for c in r.nested)]
    row['denied_inner_cand'] = len(small)
    oc = Counter(outcome_key(r) for r in small)
    for k in ('returned', 'extended'):
        row['denied_inner_%s' % k] = oc.get(k, 0)
    row['denied_inner_expanded'] = sum(v for k, v in oc.items() if k.startswith('expanded'))
    # 走势类型的转折点
    ends = {}
    for r in R:
        if r.last is not None:
            ends.setdefault(r.last.c.end.raw_index, []).append(r)
    T = an.trend_types
    turns = [t.end.raw_index for t in T[:-1]]
    row['turns'] = len(turns)
    hit = [ends[k] for k in turns if k in ends]
    row['turns_leave_end'] = len(hit)
    row['turns_cand0'] = sum(1 for rs in hit if any(r.state is DivState.CANDIDATE for r in rs))
    row['turns_cand_inner'] = sum(1 for rs in hit if not any(r.state is DivState.CANDIDATE for r in rs)
                                  and any(c.is_candidate for r in rs for c in r.nested))
    # 斜率力度（chan_engine_v2 的 seg_force）与 MACD 的一致程度：只看创了新高（新低）的
    ne = [r for r in comp if r.last.new_extreme]
    agree = sum(1 for r in ne if (slope(r.last.c) < slope(r.last.b)) == (r.state is DivState.CANDIDATE))
    row['slope_n'] = len(ne)
    row['slope_agree'] = agree
    row['slope_weaker'] = sum(1 for r in ne if slope(r.last.c) < slope(r.last.b))
    # 专题 1 的一卖一买
    if tr is not None:
        sig = [s for s in tr.records.values() if s.kind in ('S1', 'B1')]
        row['topic_s1b1'] = len(sig)
        idx = {}
        for r in comp:
            idx.setdefault((r.pivot.index, r.direction), []).append(r)
        both = 0
        for s in sig:
            d = 1 if s.kind == 'S1' else -1
            rs = idx.get((s.last.pivot, d), [])
            if any(r.was_candidate for r in rs):
                both += 1
        row['topic_also_step7'] = both
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--codes', default='')
    ap.add_argument('--freqs', default='1min,5min,30min')
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    src = LocalCsvSource()
    codes = [c for c in a.codes.split(',') if c] or src.available_codes()
    freqs = a.freqs.split(',')
    rows = []
    for i, code in enumerate(codes, 1):
        df1 = src.get_bars(code, '1min')
        for freq in freqs:
            df = df1 if freq == '1min' else Resampler.resample(df1, freq)
            an, tr, secs = run(df, freq, with_topic=(freq == '5min'))
            row = {'code': code, 'freq': freq, 'seconds': round(secs, 3)}
            row.update(metrics(an, tr))
            rows.append(row)
        print('[%d/%d] %s' % (i, len(codes), code), flush=True)
    out = pd.DataFrame(rows)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        out.to_csv(a.out, index=False, float_format='%.4f')
    pd.set_option('display.width', 220)
    pd.set_option('display.max_rows', 300)
    num = [c for c in out.columns if c not in ('code', 'freq', 'macd')]
    sums = out.groupby('freq', sort=False)[num].sum()
    print('\n各周期合计（%d 只股票）：' % len(codes))
    print(sums.T.to_string())
    print('\n比例：')
    for f, s in sums.iterrows():
        def ext(state):
            n = sum(s['%s_%s' % (state, k)] for k in OUT if k not in ('pending', 'revised'))
            return s['%s_extended' % state] / n if n else float('nan'), n
        print(f, '延伸比例：背驰段 %.3f（%d）、不成立 %.3f（%d）、还没创新高 %.3f（%d）' % (
            ext('candidate') + ext('denied') + ext('watch')))
        print(f, '转折点里是某次离开的终点 %.3f，其中当时是背驰段 %.3f、只有里层是 %.3f' % (
            s['turns_leave_end'] / max(1, s['turns']), s['turns_cand0'] / max(1, s['turns_leave_end']),
            s['turns_cand_inner'] / max(1, s['turns_leave_end'])))
        print(f, '斜率力度与 MACD 一致 %.3f（%d）' % (s['slope_agree'] / max(1, s['slope_n']), s['slope_n']))


if __name__ == '__main__':
    main()
