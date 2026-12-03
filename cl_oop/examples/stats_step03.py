# -*- coding: utf-8 -*-
"""
Step 3 的真实数据统计：笔在多只股票、多个周期上的表现，旧笔与新笔对照，并与 chan_v3 交叉核对。

    python examples/stats_step03.py                                   # cl_testdata 里全部股票
    python examples/stats_step03.py --codes 002440.SZ --freqs 1min,30min
    python examples/stats_step03.py --out docs/data/step03_stats.csv

每只股票每个周期一行（CSV），打印各周期中位数（比例类指标打印的是总体比例）。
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

from chanlun_oop import ChanAnalyzer, ChanConfig, Direction, IgnoreReason, StrokeAction  # noqa: E402
from chanlun_oop.core.stroke_state import ALL_STATES  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler, clfree_dir  # noqa: E402

REASONS = ['not_beyond', 'shared_bars', 'no_independent_bar', 'too_few_raw_bars', 'price_condition', 'not_extreme']


def chan_v3():
    root = clfree_dir()
    if os.path.exists(os.path.join(root, 'chan_v3.py')):
        sys.path.append(root)
        import chan_v3 as cv
        return cv
    return None


def endpoints(S):
    return [(f.raw_index, f.price, f.is_top) for f in ([S[0].start] + [s.end for s in S])] if S else []


def run(df, mode):
    """逐根喂K线。顺带记录：
        snaps / lag  每一笔被确认那一刻的样子、它后面还有几笔（确认滞后）；
        naive        对照规则"后面已经有两笔"判为确定时的样子；
        pc           价格条件（L77 第11段）不满足的分型，按"新的一笔 / 延伸"和顶 / 底分类。"""
    an = ChanAnalyzer(ChanConfig(stroke_mode=mode))
    snaps, lag, naive, pc = {}, [], {}, Counter()

    def on_bar(a, r):
        b, S = a.stroke_builder, a.strokes
        for s in S[max(0, b._final_upto - 3):b._final_upto]:
            if s.index not in snaps:
                snaps[s.index] = (s.start.raw_index, s.end.raw_index, s.start.price, s.end.price)
                lag.append(len(S) - 1 - s.index)
        for s in S[max(0, len(S) - 6):len(S) - 2]:
            naive.setdefault(s.index, (s.start.raw_index, s.end.raw_index, s.start.price, s.end.price))
        e = r.stroke
        if e is not None and e.action is StrokeAction.IGNORE and e.reason is IgnoreReason.PRICE_CONDITION:
            pc[('extend_' if e.anchor.type is e.fractal.type else 'new_') + ('top' if e.fractal.is_top else 'bottom')] += 1
    an.on('bar', on_bar)
    t0 = time.time()
    an.feed_dataframe(df)
    return an, snaps, lag, naive, pc, time.time() - t0


def _changed(S, snaps):
    return sum(1 for i, k in snaps.items()
               if i >= len(S) or (S[i].start.raw_index, S[i].end.raw_index, S[i].start.price, S[i].end.price) != k)


def stroke_metrics(an, snaps, lag, naive, pc):
    S, bars, raw = an.strokes, an.merged_bars, an.raw_bars
    c = an.stroke_builder.counts
    nf = max(1, len(an.fractals))
    bad_start = hidden = 0
    for s in S:
        seg = bars[s.start.index:s.end.index + 1]
        rs = raw[s.start.raw_index:s.end.raw_index + 1]
        if s.direction is Direction.UP:
            bad_start += s.start.price > min(b.low for b in seg)
            hidden += max(r.high for r in rs) > s.end.price or min(r.low for r in rs) < s.start.price
        else:
            bad_start += s.start.price < max(b.high for b in seg)
            hidden += min(r.low for r in rs) < s.end.price or max(r.high for r in rs) > s.start.price
    changed = _changed(S, snaps)
    tr = an.stroke_builder.tracker
    dur = Counter()
    log = tr.log
    for t, nxt in zip(log, log[1:] + [None]):
        if t.to is not None:
            dur[t.to.code] += (nxt.at if nxt else len(raw) - 1) - t.at
    total = max(1, sum(dur.values()))
    row = {
        'strokes': len(S), 'fractals': len(an.fractals),
        'bars_per_stroke': statistics.mean(s.bar_count for s in S) if S else 0,
        'raw_per_stroke': statistics.mean(s.raw_count for s in S) if S else 0,
        'fractal_used': (len(S) + 1) / nf,
        'new': c['new'], 'extend': c['extend'], 'undo': c['undo'] + c['undo_start'],
        'undo_per_new': (c['undo'] + c['undo_start']) / max(1, c['new']),
        'undo_blocked': c['undo_blocked:prev_beyond'] + c['undo_blocked:invalid'],
        'start_not_extreme': bad_start / max(1, len(S)), 'raw_hidden_extreme': hidden / max(1, len(S)),
        'confirmed': sum(s.is_confirmed for s in S) / max(1, len(S)),
        'confirm_lag_strokes': statistics.median(lag) if lag else 0,
        'confirmed_changed': changed, 'violations': c['violations'],
        'naive_checked': len(naive), 'naive_changed': _changed(S, naive),
        'pc_new_top': pc['new_top'], 'pc_new_bottom': pc['new_bottom'],
        'pc_extend_top': pc['extend_top'], 'pc_extend_bottom': pc['extend_bottom'],
        'state_changes': len(log), 'pass_through': tr.pass_throughs / max(1, len(log)),
    }
    for r in REASONS:
        row['ign_' + r] = c['ignore:' + r] / nf
    for st in ALL_STATES:
        row['time_' + st.code] = dur[st.code] / total
    return row


def convergence(df, full_points, offsets):
    """从第 off 根原始K线开始算，要过几笔，划分才与从头算的结果完全重合（之后一直重合到最后）。
    返回每个起点的笔数；始终不重合返回 None。"""
    where = {x: i for i, x in enumerate(full_points)}
    out = []
    for off in offsets:
        if off >= len(df) - 10:
            continue
        an = ChanAnalyzer.from_dataframe(df.iloc[off:].reset_index(drop=True))
        pts = [(r + off, p, t) for r, p, t in endpoints(an.strokes)]
        found = None
        for k, x in enumerate(pts):
            j = where.get(x)
            if j is not None and pts[k:] == full_points[j:]:
                found = k
                break
        out.append(found)
    return out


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
            an, snaps, lag, naive, pc, secs = run(df, 'old')
            row = {'code': code, 'freq': freq, 'seconds': secs}
            row.update(stroke_metrics(an, snaps, lag, naive, pc))
            new = run(df, 'new')[0]
            row['strokes_new'] = len(new.strokes)
            row['new_over_old'] = len(new.strokes) / max(1, len(an.strokes))
            if cv is not None:
                bars = cv.merge_bars(df['high'].round(2).tolist(), df['low'].round(2).tolist())
                times = df['time'].astype(str).tolist()
                row['same_as_chan_v3'] = (endpoints(an.strokes) == [(p.i, p.price, p.top) for p in cv.build_strokes(bars, times)]
                                          and endpoints(new.strokes) == [(p.i, p.price, p.top) for p in
                                                                         cv.build_strokes(bars, times, new=True)])
            offs = {'1min': [500, 3000, 20000], '5min': [100, 600, 4000], '30min': [20, 100, 700], 'D': [10, 40, 120]}
            conv = convergence(df, endpoints(an.strokes), offs.get(freq, []))
            row['converge_strokes_max'] = max([x for x in conv if x is not None], default=0)
            row['converge_failed'] = sum(x is None for x in conv)
            rows.append(row)
        print('[%d/%d] %s' % (i, len(codes), code))
    out = pd.DataFrame(rows)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        out.to_csv(a.out, index=False, float_format='%.4f')
    pd.set_option('display.width', 220)
    agg = out.drop(columns=['code']).groupby('freq', sort=False).median(numeric_only=True)
    print('\n各周期中位数（%d 只股票）：' % len(codes))
    print(agg.round(4).T.to_string())
    sums = out.groupby('freq', sort=False)[['strokes', 'strokes_new', 'new', 'undo', 'confirmed_changed', 'violations',
                                            'naive_checked', 'naive_changed', 'pc_new_top', 'pc_new_bottom',
                                            'pc_extend_top', 'pc_extend_bottom', 'converge_failed']].sum()
    print('\n各周期合计：')
    print(sums.T.to_string())
    print('\n对照规则"后面已有两笔"判为确定、后来又变的比例：')
    print((sums['naive_changed'] / sums['naive_checked']).round(5).to_string())
    if 'same_as_chan_v3' in out:
        print('\n与 chan_v3 逐个端点一致（旧笔和新笔都一致才算）：%d / %d' % (out['same_as_chan_v3'].sum(), len(out)))


if __name__ == '__main__':
    main()
