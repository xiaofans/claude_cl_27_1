# -*- coding: utf-8 -*-
"""
Step 6 演示：走势类型（标准分解）。

    python examples/step06_trend_demo.py                                  # 默认 688248.SH 5 分钟，本地数据
    python examples/step06_trend_demo.py --code 600345.SH --freq 5min
    python examples/step06_trend_demo.py --upto 12000                    # 只喂到第 12000 根K线，看那一刻的"当下"
    python examples/step06_trend_demo.py --routes                        # 另画两条级别路线的对照（要 1 分钟数据）

做四件事：
    1. 打印标准分解：每段走势类型（上涨、下跌、盘整）与中枢组（扩张）、趋势为什么在那里结束、中枢为什么不在趋势里、
       起止点是不是段内极值、确认程度；最后一段当下的样子；单图递归往上两层的规模；
    2. 静态图 docs/img/step06_<code>_<freq>_trend.png：
         上 = 全部数据：原始K线 + 线段 + 中枢 + 走势类型（半透明粗线：上涨红、下跌青、盘整灰）+ 中枢组（橙色虚框
              = 震荡区间 [DD, GG]），下面贴一条标准分解色带（盘整+盘整合成扩张，L38 第3段）；
         下 = 局部放大（默认第一段趋势附近）：再标出 a、A、b、B、c；起止点不是段内极值时，真正的极值画空心橙圈；
    3. --routes：静态图 docs/img/step06_<code>_routes.png：同一段时间，5 分钟图直接划分（多周期联立，默认路线）与
       1 分钟图单图递归出的 5 分钟级别（可选路线）——2007-07-11 答疑2："就像两个不同倍数的显微镜，看的东西当然
       不一定一样。不过，在一般情况下，没有太实质的差别，只是精确度的问题"；
    4. 重新生成算法回放页面（见 build_replay.py；--no-replay 跳过）。
"""
import argparse
import bisect
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, HERE)

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.core.trend import PivotGroup  # noqa: E402
from chanlun_oop.data import LocalCsvSource, Resampler, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402


def analyze(df, code, freq, upto=None):
    an = ChanAnalyzer(symbol=code, freq=freq)
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an


def fix_ylim(ax, an, a, b, lo_pad=0.10, hi_pad=0.14):
    bars = an.raw_bars[a:b + 1]
    lo, hi = min(x.low for x in bars), max(x.high for x in bars)
    sp = hi - lo or 1
    ax.set_ylim(lo - sp * lo_pad, hi + sp * hi_pad)


def report(an):
    print(an)
    print('\n标准分解（%d 段；盘整+盘整合成扩张，L38 第3段）：' % len(an.decomposition()))
    for x in an.decomposition():
        print('  ' + x.explain())
        if isinstance(x, PivotGroup):
            for t in x.units:
                print('      · ' + t.explain())
    T = an.trend_types
    if T:
        t = T[-1]
        print('\n当下：最后一段是%s #%d（%s），从 %s 起；%s' % (
            t.kind.label, t.index, t.status.label, t.start.price,
            '中枢 #%d %s' % (an.pivots[-1].index, an.pivots[-1].pending()) if an.pivots else ''))
    closed = [t for t in T[:-1] if t.is_trend]
    if closed:
        ok = sum(1 for t in closed if t.start_is_extreme and t.end_is_extreme)
        print('收尾的趋势 %d 段，起止点都是段内极值的 %d 段（其余是极值落在中枢的前三段里，L99 第6段：中枢的确立优先）' % (
            len(closed), ok))
    lv = an.levels(3)
    for L in lv[1:]:
        print('单图递归第 %d 层（%s）：次级别走势 %d 段 → 中枢 %d 个，走势类型 %d 段（趋势 %d）' % (
            L.depth, L.label, len(L.moves), len(L.pivots), len(L.trend_types),
            sum(1 for t in L.trend_types if t.is_trend)))


def zoom_window(an, n_units=4):
    """局部放大的窗口：第一段趋势前后各一段；没有趋势就最后 n_units 段。"""
    T = an.trend_types
    if not T:
        return 0, len(an.raw_bars) - 1
    k = next((i for i, t in enumerate(T) if t.is_trend), None)
    if k is None:
        a, b = T[max(0, len(T) - n_units)], T[-1]
    else:
        a, b = T[max(0, k - 1)], T[min(len(T) - 1, k + 1)]
    lo = max(0, a.start.raw_index - 40)
    hi = min(len(an.raw_bars) - 1, b.end.raw_index + 60)
    return lo, hi


def label_parts(ax, an, t, c, fs=10):
    """趋势里的 a、A、b、B、c（L29 第10段、L37 第2段的写法）：进入段、中枢、连接段、最后的离开段。"""
    S = an.segments
    names = 'ABCDEFGH'

    def pt(k):
        return S[k].start if k < len(S) else S[-1].end

    marks = []
    first = t.pivots[0]
    if first.first > t.start_at:
        marks.append(('a', t.start_at, first.first))
    for i, p in enumerate(t.pivots):
        marks.append((names[i], p.first, p.first + len(p.swings)))
        nxt = t.pivots[i + 1].first if i + 1 < len(t.pivots) else t.end_at
        s0 = p.first + len(p.swings)
        if nxt > s0:
            marks.append(('bcdefgh'[i], s0, nxt))
    lo, hi = ax.get_ylim()
    for name, k0, k1 in marks:
        a, b = pt(k0), pt(k1)
        x = (a.raw_index + b.raw_index) / 2.0
        if name.isupper():
            p = t.pivots[names.index(name)]
            ax.annotate(name, (x, p.zg), xytext=(0, 14), textcoords='offset points', ha='center', fontsize=fs + 2,
                        color=c.c['accent'], fontweight='bold', zorder=11)
        else:
            y = (a.price + b.price) / 2.0
            ax.annotate(name, (x, y), xytext=(10, 0), textcoords='offset points', ha='left', va='center',
                        fontsize=fs + 1, color=c.trend_color(t.kind), fontweight='bold', fontstyle='italic', zorder=11)


def figure_trend(an, out_dir, tag, zoom=None):
    P, S, T, G = an.pivots, an.segments, an.trend_types, an.pivot_groups
    D = an.decomposition()
    end = len(an.raw_bars) - 1
    nt = sum(1 for t in T if t.is_trend)
    c = ChanChart(an.raw_bars, 0, end, freq=an.freq, rows=2, height=12.5, height_ratios=[1, 1.15],
                  title='%s %s  走势类型（标准分解）：截至原始K线 #%d 收盘，%d 个中枢 → %d 段走势类型（上涨 %d、下跌 %d、'
                        '盘整 %d），中枢组 %d 个；标准分解 %d 段' % (
                            an.symbol, an.freq, end, len(P), len(T), sum(1 for t in T if t.kind.value == 'up'),
                            sum(1 for t in T if t.kind.value == 'down'), len(T) - nt, len(G), len(D)))
    ax = c.new_axes('全部数据：粗黑线 = 线段，蓝框 = 中枢，半透明粗线 = 走势类型（实线已确认 / 虚线已结束 / 点线进行中），'
                    '橙色虚框 = 中枢组的震荡区间 [DD, GG]（L20 走势级别延续定理二）')
    c.draw_raw(ax)
    fix_ylim(ax, an, 0, end, hi_pad=0.24)                    # 上面留出图例的位置
    c.draw_segments_raw(ax, S, mark_case=False, mark_start=False, lw_scale=0.45, alpha=0.7)
    c.draw_pivots_raw(ax, P, third=False, fs=7.5)
    c.draw_trend_types_raw(ax, T, G, fs=7.8, label_ranges=False)
    c.legend(ax, c.trend_legend_items(), loc='upper left', ncol=6, handlelength=2.6)
    c.add_trend_band(ax, D)

    a, b = zoom or zoom_window(an)
    c.start, c.end = a, b
    ax2 = c.new_axes('局部放大（原始K线 #%d–#%d）：a = 进入段，A、B = 中枢，b = 连接段，c = 最后的离开段'
                     '（a+A+b+B+c，L29 第10段）；空心橙圈 = 段内真正的极值（起止点不是它时，L99 第6段：中枢的确立优先）' % (a, b))
    c.draw_raw(ax2)
    fix_ylim(ax2, an, a, b, hi_pad=0.2)
    c.draw_segments_raw(ax2, [s for s in S if s.end.raw_index >= a and s.start.raw_index <= b], mark_case=False,
                        mark_start=False, fs=9)
    c.draw_pivots_raw(ax2, [p for p in P if p.end.raw_index >= a and p.start.raw_index <= b], gg_dd=True, fs=8.5)
    c.draw_trend_types_raw(ax2, T, G, fs=9)
    for t in T:
        if t.is_trend and t.end.raw_index >= a and t.start.raw_index <= b:
            label_parts(ax2, an, t, c)
    c.legend(ax2, c.segment_legend_items()[:3] + c.pivot_legend_items()[:3], loc='upper left', ncol=6,
             handlelength=3.6)
    return c.save(os.path.join(out_dir, '%s_trend.png' % tag))


def figure_routes(code, df1, out_dir, src_name='local'):
    """同一段时间：5 分钟图直接划分（上） vs 1 分钟图单图递归出的 5 分钟级别（下）。"""
    df5 = Resampler.resample(df1, '5min')
    an5 = ChanAnalyzer.from_dataframe(df5, symbol=code, freq='5min')
    an1 = ChanAnalyzer.from_dataframe(df1, symbol=code, freq='1min')
    lv = an1.levels(2)
    if len(lv) < 2:
        print('1 分钟数据太短，递归不出 5 分钟级别')
        return None
    L2 = lv[1]
    times = [b.time for b in an5.raw_bars]

    def x_of(t):
        return min(len(times) - 1, bisect.bisect_left(times, t))

    end = len(an5.raw_bars) - 1
    c = ChanChart(an5.raw_bars, 0, end, freq='5min', rows=2, height=11.5,
                  title='%s 两条级别路线：5 分钟图直接划分 %d 个 5 分钟中枢、%d 段趋势；1 分钟图单图递归 %d 个 5 分钟中枢、%d 段趋势' % (
                      code, len(an5.pivots), sum(1 for t in an5.trend_types if t.is_trend), len(L2.pivots),
                      sum(1 for t in L2.trend_types if t.is_trend)))
    ax = c.new_axes('路线一（默认，多周期联立）：5 分钟K线图上，线段构成 5 分钟中枢（L63），再分解成 5 分钟走势类型')
    c.draw_raw(ax)
    fix_ylim(ax, an5, 0, end, hi_pad=0.2)
    c.draw_segments_raw(ax, an5.segments, mark_case=False, mark_start=False, lw_scale=0.45, alpha=0.7)
    c.draw_pivots_raw(ax, an5.pivots, third=False, fs=7.5)
    c.draw_trend_types_raw(ax, an5.trend_types, an5.pivot_groups, fs=7.8, label_ranges=False)
    c.legend(ax, c.trend_legend_items()[:4], loc='upper left', ncol=4, handlelength=2.6)
    ax2 = c.new_axes('路线二（可选，单图递归）：1 分钟图的走势类型当作次级别走势（细橙线），三段重叠构成 5 分钟中枢（橙框）'
                     '——2007-07-11 答疑7："有了最低级别，按中枢和走势类型的递归定义，后面的级别就可以严格推出来了"')
    c.draw_raw(ax2)
    fix_ylim(ax2, an5, 0, end, hi_pad=0.2)
    from matplotlib.patches import Rectangle
    col = c.c['accent2']
    for m in L2.moves:
        ax2.plot([x_of(m.start.time), x_of(m.end.time)], [m.start.price, m.end.price], color=col, lw=1.1, alpha=0.8,
                 zorder=5)
    for p in L2.pivots:
        x0, x1 = x_of(p.start.time), x_of(p.end.time)
        ax2.add_patch(Rectangle((x0, p.zd), max(1, x1 - x0), max(p.zg - p.zd, 0.001), facecolor=col, alpha=0.18,
                                edgecolor=col, lw=1.6, zorder=6))
    for t in L2.trend_types:
        if t.is_trend:
            ax2.plot([x_of(t.start.time), x_of(t.end.time)], [t.start.price, t.end.price], color=c.trend_color(t.kind),
                     lw=7, alpha=0.38, solid_capstyle='round', zorder=4.6)
    for p in an5.pivots:                                     # 路线一的中枢画成淡蓝虚框，便于对照
        ax2.add_patch(Rectangle((p.start.raw_index, p.zd), p.end.raw_index - p.start.raw_index, p.zg - p.zd,
                                facecolor='none', edgecolor=c.c['accent'], lw=1.0, ls=(0, (3, 3)), zorder=5.5,
                                alpha=0.8))
    c.legend(ax2, [('1 分钟走势类型的连接（次级别走势）', dict(color=col, lw=1.2)),
                   ('递归出的 5 分钟中枢', dict(color=col, lw=6, alpha=0.35)),
                   ('5 分钟图直接划分的中枢（对照）', dict(color=c.c['accent'], lw=1.0, ls=(0, (3, 3))))],
             loc='upper left', ncol=3, handlelength=2.6)
    return c.save(os.path.join(out_dir, 'step06_%s_routes.png' % code.replace('.', '')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='688248.SH')
    ap.add_argument('--freq', default='5min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根原始K线（模拟当下），默认全部')
    ap.add_argument('--zoom', default='', help='局部放大的原始K线序号范围，如 2000:3200（默认第一段趋势附近）')
    ap.add_argument('--routes', action='store_true', help='另画两条级别路线的对照（要 1 分钟数据）')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()

    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    if a.source == 'local' and a.freq != '1min':
        df1 = src.get_bars(a.code, '1min')
        df = Resampler.resample(df1, a.freq)
    else:
        df = src.get_bars(a.code, a.freq)
        df1 = df if a.freq == '1min' else None
    an = analyze(df, a.code, a.freq, a.upto)
    report(an)
    tag = 'step06_%s_%s' % (a.code.replace('.', ''), a.freq)
    zoom = tuple(int(x) for x in a.zoom.split(':')) if a.zoom else None
    print('\n静态图：', figure_trend(an, a.img, tag, zoom))
    if a.routes:
        if df1 is None:
            df1 = src.get_bars(a.code, '1min')
        print('静态图：', figure_routes(a.code, df1, a.img))
    if a.replay:
        from build_replay import build as build_replay
        print('回放页面：', build_replay(code=a.code, source=a.source, piv_freq=a.freq) + '#step6')


if __name__ == '__main__':
    main()
