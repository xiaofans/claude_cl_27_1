# -*- coding: utf-8 -*-
"""
Step 4 演示：线段。

    python examples/step04_segment_demo.py                                  # 默认 002440.SZ 30 分钟，本地数据
    python examples/step04_segment_demo.py --code 001317.SZ --freq 5min
    python examples/step04_segment_demo.py --source tushare --code 002440.SZ --freq 30min
    python examples/step04_segment_demo.py --upto 1079                     # 只喂到第 1079 根K线，看那一刻的"当下"

做四件事：
    1. 打印"当下"的线段：方向、端点、笔数、状态、结束情况（第一种 / 第二种），以及最后一段离结束还差什么；
    2. 静态图 docs/img/step04_<code>_<freq>_segment.png：
         上 = 全部数据：原始K线 + 笔（细）+ 线段（粗：实线已确认、虚线已结束、点线进行中），①② 标结束情况，
              橙圈标"起点不是段内极值"（L78 第16段）；
         下 = 局部放大（默认最后 4 段），同时画出最后一段的特征元素（与线段反向的笔）；
    3. 静态图 docs/img/step04_<code>_<freq>_vs_v3.png：默认（按原文 L78 第16–18段）与 chan_v3 做法
       （segment_extreme_endpoints=True）在同一数据上的差异；
    4. 重新生成算法回放页面 docs/html/缠论算法回放.html（换了股票、周期时写到 docs/html/缠论算法回放_<代码>_<周期>.html；见 build_replay.py；--no-replay 跳过）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, HERE)

from chanlun_oop import ChanAnalyzer, ChanConfig, EndCase  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402
from build_replay import build as build_replay  # noqa: E402


def analyze(df, code, freq, upto=None, extreme=False):
    an = ChanAnalyzer(ChanConfig(segment_extreme_endpoints=extreme), symbol=code, freq=freq)
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an


def stroke_items(c):
    return [('笔', dict(color=c.c['violet'], lw=1.2))]


def draw_features(c, ax, an, seg):
    """最后一段的特征元素：与线段反向的笔，画成横跨这一笔的淡框（转折点之前蓝、之后橙）。"""
    from matplotlib.patches import Rectangle
    P = an.stroke_builder.endpoints
    fv = seg.feature_view()
    if fv is None:
        return
    T = fv.turn
    for i in range(seg.start_at + 1, len(P) - 1, 2):
        a, b = P[i], P[i + 1]
        if b.raw_index < c.start:
            continue
        col = c.c['accent'] if i < T else c.c['accent2']
        lo, hi = min(a.price, b.price), max(a.price, b.price)
        ax.add_patch(Rectangle((a.raw_index, lo), b.raw_index - a.raw_index, hi - lo, facecolor=col, alpha=0.10,
                               edgecolor=col, linewidth=0.9, zorder=1))


def case_counts(S):
    """最终各段的结束情况：第一种、第二种、第二种情况里同时确认的下一段。"""
    return [sum(1 for s in S if s.case is c) for c in (EndCase.CASE1, EndCase.CASE2, EndCase.CASE2_NEXT)]


def figure_now(an, start, end, out_dir, tag):
    S = an.segments
    st = an.segment_builder.stats
    c1, c2, c2n = case_counts(S)
    c = ChanChart(an.raw_bars, 0, len(an.raw_bars) - 1, freq=an.freq, rows=2, height=11.0, height_ratios=[1, 1.15],
                  title='%s %s  线段：截至原始K线 #%d 收盘，%d 笔 → %d 段（已确认 %d）；已结束的段：第一种情况 %d、'
                        '第二种 %d（同时确认的下一段 %d）；暂定的结束被推翻 %d 次' % (
                            an.symbol, an.freq, len(an.raw_bars) - 1, len(an.strokes), len(S),
                            sum(s.is_confirmed for s in S), c1, c2, c2n, st['revoke']))
    ax = c.new_axes('全部数据：细紫线 = 笔，粗黑线 = 线段（实线已确认 / 虚线已结束 / 点线进行中）；'
                    '① 第一种情况、② 第二种情况、②\' 第二种情况里同时确认的下一段；橙圈 = 起点不是段内极值')
    c.draw_raw(ax)
    c.draw_strokes_raw(ax, an.strokes, with_status=False, lw_scale=0.55)
    c.draw_segments_raw(ax, S)
    c.legend(ax, stroke_items(c) + c.segment_legend_items(), loc='upper left', ncol=3, handlelength=4.2)

    z0 = max(start, 0)
    zc = ChanChart(an.raw_bars, z0, end, freq=an.freq)          # 只借用它的坐标窗口
    c.start, c.end = zc.start, zc.end
    ax2 = c.new_axes('局部放大（原始K线 #%d–#%d）：淡框 = 最后一段的特征元素（与线段反向的笔；蓝 = 转折点之前，橙 = 之后）'
                     % (c.start, c.end))
    c.draw_raw(ax2)
    c.draw_strokes_raw(ax2, [s for s in an.strokes if s.end.raw_index >= c.start])
    if S:
        draw_features(c, ax2, an, S[-1])
    c.draw_segments_raw(ax2, [s for s in S if s.end.raw_index >= c.start], fs=9.5)
    plt_fix_ylim(ax2, an, c.start, c.end)
    return c.save(os.path.join(out_dir, '%s_segment.png' % tag))


def plt_fix_ylim(ax, an, a, b):
    bars = an.raw_bars[a:b + 1]
    lo, hi = min(x.low for x in bars), max(x.high for x in bars)
    sp = hi - lo or 1
    ax.set_ylim(lo - sp * 0.10, hi + sp * 0.12)


def figure_vs_v3(an, v3, out_dir, tag):
    """默认与 chan_v3 做法的差异：只画两边端点不同的区域。"""
    A = {(s.end.raw_index, s.end.price) for s in an.segments} | {(s.start.raw_index, s.start.price) for s in an.segments}
    B = {(s.end.raw_index, s.end.price) for s in v3.segments} | {(s.start.raw_index, s.start.price) for s in v3.segments}
    diff = sorted(i for i, _ in A ^ B)
    n = len(an.raw_bars)
    if diff:
        a, b = max(0, diff[0] - 250), min(n - 1, diff[-1] + 250)
    else:
        a, b = 0, n - 1
    c = ChanChart(an.raw_bars, a, b, freq=an.freq, height=6.8,
                  title='%s %s  默认（按原文）与 chan_v3 做法的线段：%d 段 vs %d 段，端点不同 %d 处' % (
                      an.symbol, an.freq, len(an.segments), len(v3.segments), len(A ^ B)))
    ax = c.new_axes('黑色粗线 = 默认（segment_extreme_endpoints=False：破坏确认后前一段固定，L78 第16–18段）；'
                    '橙色线 = chan_v3 做法（=True：端点始终是段内极值，会回退改动前面的线段）')
    c.draw_raw(ax)
    c.draw_strokes_raw(ax, [s for s in an.strokes if s.end.raw_index >= a], with_status=False, lw_scale=0.55)
    c.draw_segments_raw(ax, [s for s in an.segments if s.end.raw_index >= a], with_status=False)
    c.draw_segments_raw(ax, [s for s in v3.segments if s.end.raw_index >= a], color=c.c['accent2'],
                        with_status=False, mark_case=False, mark_start=False, lw_scale=0.55, alpha=1.0)
    lo, hi = ax.get_ylim()
    for i, p in sorted(A ^ B):
        if a <= i <= b:
            ax.axvline(i, color=c.c['accent2'], lw=0.8, ls=(0, (2, 3)), alpha=0.6, zorder=1)
    c.legend(ax, [('默认（按原文）', dict(color=c.c['ink'], lw=3.3)),
                  ('chan_v3 做法', dict(color=c.c['accent2'], lw=1.8)),
                  ('起点不是段内极值', c.segment_legend_items()[-1][1])], loc='upper left', handlelength=4.2)
    return c.save(os.path.join(out_dir, '%s_vs_v3.png' % tag))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='002440.SZ')
    ap.add_argument('--name', default=None, help='股票名称（只用于回放页面的标题），默认按代码查')
    ap.add_argument('--freq', default='30min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根原始K线（模拟当下），默认全部')
    ap.add_argument('--zoom', type=int, default=4, help='下图放大最后几段')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()

    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    an = analyze(df, a.code, a.freq, a.upto)
    print(an)
    print('\n当下（原始K线 #%d 收盘）的线段：' % (len(an.raw_bars) - 1))
    for s in an.segments:
        print('  ' + s.explain())
        if s.end_info is not None and s.index >= len(an.segments) - 4:
            print('      ' + s.end_info.explain(s.direction))
    if an.segments:
        last = an.segments[-1]
        fv = last.feature_view()
        print('\n最后一段离结束还差什么：')
        if fv.e2 is None:
            print('  转折点 %s 之后还没有反向的笔。' % an.stroke_builder.endpoints[fv.turn].price)
        else:
            e1 = fv.before[fv.e1].interval() if fv.e1 is not None else '—'
            print('  第一元素 %s，第二元素 %s（%s缺口），第三元素 %s' % (
                e1, fv.e2.interval(), '有' if fv.gap else '没有', fv.e3.interval() if fv.e3 else '还没出现'))
    st = an.segment_builder.stats
    print('\n已结束的段：第一种情况 %d、第二种情况 %d、第二种情况里同时确认的下一段 %d' % tuple(case_counts(an.segments)))
    print('划分过程的动作次数（end_* 含后来被推翻的暂定结束）：%s' % ', '.join('%s %d' % kv for kv in sorted(st.items())))

    tag = 'step04_%s_%s' % (a.code.replace('.', ''), a.freq)
    S = an.segments
    z0 = S[-a.zoom].start.raw_index - 30 if len(S) >= a.zoom else 0
    print('\n静态图：', figure_now(an, z0, len(an.raw_bars) - 1, a.img, tag))
    v3 = analyze(df, a.code, a.freq, a.upto, extreme=True)
    print('静态图：', figure_vs_v3(an, v3, a.img, tag))
    if a.replay:
        print('回放页面：', build_replay(code=a.code, freq=a.freq, name=a.name, source=a.source) + '#step4')


if __name__ == '__main__':
    main()
