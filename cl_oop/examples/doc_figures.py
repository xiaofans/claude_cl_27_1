# -*- coding: utf-8 -*-
"""
文档用的示意图（手工构造的小例子，逐条对应原文规则）。

    python examples/doc_figures.py            # 输出到 docs/img/

    step01_rules.png           包含处理四条规则：向上合并、向下合并、顺序原则、方向的定义
    step02_patterns.png        L62 图7 的完全分类：上升K线 / 顶分型 / 下降K线 / 底分型 = 方向序列的四种组合
    step02_hidden_extreme.png  推论3 的边界：下降途中"低低"合并会丢掉被合并K线更高的高点
    step03_rules.png           成笔的距离条件：L62 图3 / 图4 / 图5 与新笔（判定由 StrokeBuilder 实际算出）
    step03_steps.png           L77 三步骤：一个构造的例子，每个分型的处理结果都由程序给出
    step03_edge_cases.png      两个边角情形：① 撤销（及做不成的情况）；② 终点必须是极值
    step03_l91_states.png      L91 笔状态：一个干净的锯齿走势上，四种状态依次出现
    step04_two_cases.png       线段划分的两种情况：特征序列、标准特征序列、分型的三个元素、缺口（L67）
    step04_inclusion.png       特征序列的包含：转折点之后合并（L79）、第二特征序列严格包含（L81）、待破坏的顶点（09-19 答疑）
    step04_special.png         当下过程：暂定的结束与推翻（L71 第7段）、确认后起点被越过（L78 第16段）、L77 第25段
    step05_definition.png      中枢的成立（回升形成 / 回调形成、前三段要完成）、延伸与 Z 走势段、离开与第三类买点
    step05_third_points.png    原文例题：L57 的三卖、L54 的三卖与"一个价位"、L61 至少 5 段、L61 的重新组合；确认程度
    step05_relations.png       前后两个中枢（L20 中心定理二：上涨 / 下跌 / 扩张）与 9 段升级（L33，3+3+3）
    step06_rules.png           走势类型的标准分解：上涨 a+A+b+B+c、扩张（中枢组）、最后一个中枢的扩张（L29、L43 第13段）、
                               回到最后一个中枢（L29 第8–9段）、V 型顶与陷阱式（L99、L16）、中枢的确立优先于极值（L99 第6段）
    topic_l25_schematic.png    专题 L25 第7段：标准的两个中枢的上涨在 MACD 上的形态，入场点与背驰出场（构造的走势，
                               中枢、第三类买点由 PivotDetector 算出，MACD 由 MacdCalculator 在构造的收盘价上算出）
    step07_rules.png           背驰：比较哪两段（c 对 b）、趋势背驰（L37）与盘整背驰、c 没有三买、B 没把黄白线拉回 0 轴、
                               当下的三种状态（同一段 c 走出来的过程）
    step07_outcomes.png        这次离开之后的结局：回到中枢、扩张（只碰到 GG / 回到区间 / 穿过）、延伸
    step07_nesting.png         区间套：中枢层、线段层、笔层（按 L61 第7段给 65–72 编号）
    step08_classes.png         三类买卖点：一段完整的下跌—上涨—下跌里依次出现的三卖、盘整背驰点、一买、二买、三买、一卖、二卖
    step08_second.png          第二类：一买之后的二买（中枢之下 / 二三合一 / 中枢之中）、跌破一买的盘整背驰、小转大、其后越不越过 H1
    step08_third.png           第三类：新生与扩张（回试在 GG 之外 / 进了震荡区间）、第二个中枢的三买、当下的候选与失效（逐根长出来）
    step09_rules.png           级别递归：L54 的例子（线段 → 1 分钟走势类型 → 5 分钟中枢 [d3, g5]）、L33 的 3+3+3
    step09_pairs.png           （对照：多周期联立）L91 笔状态矩阵：相邻两级的 16 种组合（第16段的等级、第14–15段的阶段）与一笔转向前的经过
    step10_rules.png           回测：三买入场与 E1（L79 第12段）、中枢上移中 E2 卖一半与 E1（L79 第13段）、一买类的 E1 起点
                               （L86 第21段）、成交的时间顺序（下一根开盘、T+1、涨跌停、费用、除权）
    step11_rules.png           同级别分解：3+3（L38 第3段）、两个不延伸的中枢 = 趋势与推翻（L42 答疑3、答疑16）、延伸 6 段拆成
                               盘整、离开段有力看回头（L43 第13段）、不创新高时终点放在高点、扩张（L38 答疑12）
    topic02_rules.png          专题 2：30 分钟级别的程式——二买 / 第一个中枢的三买入场（离点位不远、同一依据只做一次）、
                               E1 / X0、XN（区间套）/ XS 背驰出场与 B3R 回补、逐根检查的顺序
    Step 7 的例子都是构造的走势（端点之间余弦插值成逐根收盘价，MACD 真算），线段逐段喂给 PivotDetector、
    TrendTypeBuilder、DivergenceTracker，判断与结局都是程序给出的。

Step 4 的例子直接给出笔的端点价格（与 tests/test_step04_segment.py 相同），横轴是笔端点的序号，
线段的划分、结束情况、特征序列的三个元素都由 SegmentBuilder 实际算出。
Step 5 的例子直接给出线段的端点价格（与 tests/test_step05_pivot.py 相同），横轴是线段端点的序号，
中枢、区间、GG / DD、第三类买卖点、前后中枢的关系都由 PivotDetector 实际算出。
Step 6 的例子与 tests/test_step06_trend.py 相同：走势类型、中枢组、分界点都由 TrendTypeBuilder 实际算出。

Step 3 的例子都用"逐根移动 1 的中心价"构造（与 tests/test_step03_stroke.py 相同）：每根K线 [c-0.4, c+0.4]，
相邻K线没有包含，合并K线 = 原始K线，分型正好在拐点上。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop import (ChanAnalyzer, ChanConfig, IgnoreReason, Move, RawBar, StrokeAction,  # noqa: E402
                         find_fractals, find_pivots, macd_of, merge_bars)
from chanlun_oop.core.enums import Direction  # noqa: E402
from chanlun_oop.core.macd import Force  # noqa: E402
from chanlun_oop.core.same_level import SameLevelTracker  # noqa: E402
from chanlun_oop.viz.style import LIGHT as C, setup_matplotlib  # noqa: E402

plt = setup_matplotlib()
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

OUT = os.path.join(PROJECT, 'docs', 'img')


def raws(pairs):
    return [RawBar(i, i, (h + l) / 2, float(h), float(l), (h + l) / 2) for i, (h, l) in enumerate(pairs)]


def bar(ax, x, h, l, color=None, fill=None, w=0.5, ls='-', lw=1.4, label=None, label_side='top', z=3):
    color = color or C['raw_dark']
    ax.add_patch(Rectangle((x - w / 2, l), w, h - l, facecolor=fill if fill else 'none', edgecolor=color,
                           linewidth=lw, linestyle=ls, zorder=z))
    if label:
        y = h + 0.18 if label_side == 'top' else l - 0.18
        ax.text(x, y, label, ha='center', va='bottom' if label_side == 'top' else 'top', fontsize=8.5,
                color=C['ink2'])


def frame(ax, title, ylo, yhi, xlo, xhi):
    ax.set_xlim(xlo, xhi)
    ax.set_ylim(ylo, yhi)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_facecolor(C['surface'])
    ax.set_title(title, loc='left', fontsize=11, color=C['ink'], fontweight='bold', pad=8)


def arrow(ax, x0, x1, y):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle='-|>', mutation_scale=14, color=C['muted'], lw=1.2))


def iv(h, l):
    return '[%g, %g]' % (l, h)


# ============================================================================ Step 1：四条规则
def step01_rules():
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.4), facecolor=C['surface'])

    # (a) 向上合并
    ax = axes[0]
    frame(ax, '① 向上：取高高  [max d, max g]', 6.6, 13.6, -0.6, 5.2)
    bar(ax, 0, 10, 8, label='n-1 ' + iv(10, 8))
    bar(ax, 1, 12, 9, label='n ' + iv(12, 9))
    bar(ax, 2, 11.5, 9.5, color=C['accent'], label='n+1', label_side='bottom')
    arrow(ax, 2.6, 3.5, 10.5)
    bar(ax, 4.2, 12, 9.5, color=C['up'], fill='#fbe3e3', label=iv(12, 9.5))
    ax.text(0.0, 7.0, 'g(n)=12 ≥ g(n-1)=10 → 向上\nn+1 落在 n 之内 → 合并', fontsize=8.5, color=C['ink2'], va='bottom')

    # (b) 向下合并
    ax = axes[1]
    frame(ax, '② 向下：取低低  [min d, min g]', 6.6, 13.6, -0.6, 5.2)
    bar(ax, 0, 12, 9, label='n-1 ' + iv(12, 9))
    bar(ax, 1, 10, 8, label='n ' + iv(10, 8))
    bar(ax, 2, 9.5, 8.5, color=C['accent'], label='n+1', label_side='bottom')
    arrow(ax, 2.6, 3.5, 9.2)
    bar(ax, 4.2, 9.5, 8, color=C['down'], fill='#dff1ea', ls=(0, (3, 2)), label=iv(9.5, 8))
    ax.text(0.0, 6.75, 'g(n)=10 < g(n-1)=12 → 向下', fontsize=8.5, color=C['ink2'], va='bottom')

    # (c) 顺序原则
    ax = axes[2]
    frame(ax, '③ 顺序原则：包含不传递', 2.6, 11.8, -0.6, 6.4)
    bar(ax, 0, 8, 4, label='0')
    bar(ax, 1, 10, 5, label='1')
    bar(ax, 2, 9, 6, color=C['accent'], label='2 ⊂ 1', label_side='bottom')
    bar(ax, 3, 9.5, 4, label='3 ⊃ 2', label_side='bottom')
    arrow(ax, 3.55, 4.25, 7.0)
    bar(ax, 4.7, 10, 6, color=C['up'], fill='#fbe3e3', label='1+2 ' + iv(10, 6))
    bar(ax, 5.6, 9.5, 4, color=C['down'], ls=(0, (3, 2)), label='3', label_side='bottom')
    ax.text(-0.4, 10.9, '先合并 1、2 得 [6, 10]，再拿它和 3 比：\n3 的低点 4 < 6、高点 9.5 < 10 → 无包含，3 是新K线',
            fontsize=8.5, color=C['ink2'], va='bottom')

    # (d) 方向的严格定义
    ax = axes[3]
    frame(ax, '④ 方向（L65 第6段）', 6.6, 13.6, -0.6, 4.4)
    bar(ax, 0.6, 10.5, 8, label='n-1')
    bar(ax, 1.8, 12, 9, color=C['up'], label='n')
    bar(ax, 3.0, 11, 9.5, color=C['accent'], label='n+1', label_side='bottom')
    ax.axhline(10.5, xmin=0.12, xmax=0.55, color=C['muted'], lw=0.8, ls=':')
    ax.axhline(12, xmin=0.36, xmax=0.78, color=C['muted'], lw=0.8, ls=':')
    ax.text(-0.4, 6.75, 'n 与 n+1 包含、n 与 n-1 不包含时：\n  gn ≥ g(n-1) 称向上；dn ≤ d(n-1) 称向下\n'
                       '两者不可能同时成立（否则 n 与 n-1 就包含了）', fontsize=8.5, color=C['ink2'], va='bottom')
    fig.suptitle('包含处理的四条规则（L62 第7段、L65 第3–7段）', x=0.01, ha='left', fontsize=13, color=C['ink'],
                 fontweight='bold')
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    path = os.path.join(OUT, 'step01_rules.png')
    fig.savefig(path, dpi=150, facecolor=C['surface'])
    plt.close(fig)
    return path


# ============================================================================ Step 2：四种组合
def step02_patterns():
    fig = plt.figure(figsize=(15, 6.2), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 1.05], hspace=0.45)
    pats = [('上升K线  ↑↑', [(9, 7), (10.5, 8), (12, 9.5)], None),
            ('顶分型  ↑↓', [(9, 7), (12, 9.5), (10.5, 8)], 'top'),
            ('下降K线  ↓↓', [(12, 9.5), (10.5, 8), (9, 7)], None),
            ('底分型  ↓↑', [(12, 9.5), (9, 7), (10.5, 8)], 'bottom')]
    for j, (name, bs, fx) in enumerate(pats):
        ax = fig.add_subplot(gs[0, j])
        frame(ax, name, 5.2, 13.6, -0.8, 2.8)
        for x, (h, l) in enumerate(bs):
            up = x > 0 and h > bs[x - 1][0]
            col = C['raw_dark'] if x == 0 else (C['up'] if up else C['down'])
            bar(ax, x, h, l, color=col, fill=(C['surface'] if up or x == 0 else '#dff1ea'),
                ls='-' if (up or x == 0) else (0, (3, 2)))
            if x > 0:
                ax.text(x - 0.5, 5.45, '↑' if up else '↓', ha='center', fontsize=12, color=C['muted'])
        if fx == 'top':
            ax.plot([1], [12.6], marker='v', markersize=10, color=C['ink'])
            ax.text(1, 13.05, '顶', ha='center', fontsize=9, color=C['ink2'])
        if fx == 'bottom':
            ax.plot([1], [6.55], marker='^', markersize=10, color=C['ink'])
            ax.text(1.3, 6.55, '底', ha='left', va='center', fontsize=9, color=C['ink2'])

    # 下：一段合并K线序列，分型 = 方向转折
    ax = fig.add_subplot(gs[1, :])
    seq = [(10, 8), (11, 9), (12.5, 10), (11.5, 9.2), (10.6, 8.4), (11.4, 9), (12.2, 9.8), (13.4, 10.8),
           (12.6, 10.2), (13.1, 10.5), (12.2, 9.6), (11.1, 8.8), (10.2, 7.9), (10.9, 8.5), (11.8, 9.3)]
    data = raws(seq)
    mb = merge_bars(data)
    fs = find_fractals(mb)
    frame(ax, '合并后的序列：每根K线相对前一根只有 ↑ / ↓，顶分型 = ↑ 转 ↓，底分型 = ↓ 转 ↑（所以顶、底必然交替）',
          5.0, 14.6, -0.8, len(mb) - 0.2)
    for m in mb:
        up = m.direction is None or int(m.direction) == 1
        col = C['up'] if up else C['down']
        bar(ax, m.index, m.high, m.low, color=col if m.index else C['raw_dark'],
            fill=(C['surface'] if up else '#dff1ea'), ls='-' if up else (0, (3, 2)), w=0.46)
        if m.index:
            ax.text(m.index, 5.2, '↑' if up else '↓', ha='center', fontsize=11, color=C['muted'])
    for f in fs:
        if f.is_top:
            ax.plot([f.index], [f.price + 0.45], marker='v', markersize=10, color=C['ink'])
            ax.text(f.index, f.price + 0.85, '顶 %g' % f.price, ha='center', fontsize=8.5, color=C['ink2'])
        else:
            ax.plot([f.index], [f.price - 0.45], marker='^', markersize=10, color=C['ink'])
            ax.text(f.index, f.price - 1.5, '底 %g' % f.price, ha='center', fontsize=8.5, color=C['ink2'])
    fig.suptitle('分型 = 方向的转折（L62 第4段定义、第8段与图7的完全分类）', x=0.01, ha='left', fontsize=13,
                 color=C['ink'], fontweight='bold')
    path = os.path.join(OUT, 'step02_patterns.png')
    fig.savefig(path, dpi=150, facecolor=C['surface'], bbox_inches='tight', pad_inches=0.25)
    plt.close(fig)
    return path


# ============================================================================ Step 2：推论3 的边界
def step02_hidden_extreme():
    pairs = [(14, 11), (13.5, 9), (15, 8.5), (14, 9), (12, 8.6)]
    data = raws(pairs)
    mb = merge_bars(data)
    fs = find_fractals(mb)
    fig, ax = plt.subplots(figsize=(9.5, 4.6), facecolor=C['surface'])
    frame(ax, '顶分型的顶 = 中间那根合并K线里真实的最高价，但不一定是三根合并K线覆盖范围里的最高价', 7.0, 16.6, -0.8, 5.0)
    for r in data:
        bar(ax, r.index, r.high, r.low, color=C['raw'], fill=C['raw'], w=0.22, lw=0.8, z=2)
        ax.text(r.index, 7.25, '原始 %d\n%s' % (r.index, iv(r.high, r.low)), ha='center', fontsize=7.8, color=C['muted'])
    for m in mb:
        up = m.direction is None or int(m.direction) == 1
        col = C['up'] if up else C['down']
        ax.add_patch(Rectangle((m.raw_start - 0.42, m.low), m.raw_end - m.raw_start + 0.84, m.high - m.low,
                               facecolor='none', edgecolor=col, linewidth=1.6, linestyle='-' if up else (0, (3, 2)),
                               zorder=4))
        ax.text(m.raw_end + 0.48, m.high, '#%d %s' % (m.index, iv(m.high, m.low)), fontsize=8, color=C['ink2'],
                va='center')
    top = [f for f in fs if f.is_top][0]
    ax.plot([top.raw_index], [top.price + 0.4], marker='v', markersize=10, color=C['ink'])
    ax.text(top.raw_index, top.price + 0.8, '顶分型的顶 14', ha='center', fontsize=9, color=C['ink'])
    ax.annotate('原始K线 2 的高点 15：它与原始K线 1 包含，\n合并K线 #1 比 #0 低，按"低低"合并，高点取 13.5，15 被丢掉',
                xy=(2, 15), xytext=(2.7, 16.0), fontsize=8.5, color=C['ink2'],
                arrowprops=dict(arrowstyle='->', color=C['muted'], lw=1))
    path = os.path.join(OUT, 'step02_hidden_extreme.png')
    fig.savefig(path, dpi=150, facecolor=C['surface'], bbox_inches='tight', pad_inches=0.25)
    plt.close(fig)
    return path


# ============================================================================ Step 3：构造用的工具
def walk(*points):
    """逐根移动 1 的中心价，依次经过给定的点；列表里的数原样插入（跳空）。同 tests/_helpers.walk。"""
    out = []
    for p in points:
        if isinstance(p, list):
            out.extend(float(x) for x in p)
            continue
        if not out:
            out.append(float(p))
            continue
        step = 1.0 if p > out[-1] else -1.0
        while abs(out[-1] - p) > 1e-9:
            out.append(out[-1] + step)
    return out


def centers(cs, half=0.4):
    return raws([(c + half, c - half) for c in cs])


def run(data, upto=None, **cfg):
    """逐根喂给 ChanAnalyzer；upto：只喂到第 upto 根（含）。返回 (analyzer, 有分型的那些 StrokeEvent)。"""
    an, evs = ChanAnalyzer(ChanConfig(**cfg)), []
    for r in data[:None if upto is None else upto + 1]:
        res = an.feed(r)
        if res.stroke is not None:
            evs.append(res.stroke)
    return an, evs


def draw_bars(ax, data, color=None, w=0.46):
    for r in data:
        bar(ax, r.index, r.high, r.low, color=color or C['raw_dark'], w=w, lw=1.1)


def draw_strokes(ax, strokes, color=None, lw=2.4, ls='-', alpha=1.0, z=5):
    for s in strokes:
        ax.plot([s.start.raw_index, s.end.raw_index], [s.start.price, s.end.price], color=color or C['violet'],
                lw=lw, ls=ls, alpha=alpha, zorder=z, solid_capstyle='round')


def mark(ax, f, used=True, label=None, off=0.42, fs=8.2, color=None):
    y = f.price + off if f.is_top else f.price - off
    if used:
        ax.plot([f.raw_index], [y], marker='v' if f.is_top else '^', markersize=8.5, color=color or C['ink'], zorder=7)
    else:
        ax.plot([f.raw_index], [y], marker='x', markersize=6.5, color=C['muted'], zorder=7, markeredgewidth=1.4)
    if label:
        ax.text(f.raw_index, y + (0.42 if f.is_top else -0.42), label, ha='center', va='bottom' if f.is_top else 'top',
                fontsize=fs, color=C['ink2'], zorder=8)


def shade(ax, an, f, alpha=0.13):
    """分型的三根合并K线：顶分型淡红、底分型淡青。"""
    b = an.merged_bars
    x0, x1 = b[f.index - 1].raw_start - 0.45, b[f.index + 1].raw_end + 0.45
    ax.axvspan(x0, x1, color=C['up'] if f.is_top else C['down'], alpha=alpha, zorder=0, lw=0)


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=150, facecolor=C['surface'], bbox_inches='tight', pad_inches=0.25)
    plt.close(fig)
    return path


def verdict(ev):
    if ev.action is StrokeAction.NEW:
        return '√ 成笔'
    return '× ' + ev.reason.label


# ============================================================================ Step 3：成笔的距离条件
def step03_rules():
    """L62 第6段 图3、图4、图5，以及新笔（2007-09-18 第4段）。旧笔、新笔的判定都由程序算出。"""
    cases = [
        ('图3：顶和底共用一根K线', 'L62 第6段：违反结合律，不算一笔', centers([11, 10, 11, 12, 11])),
        ('图4：顶和底之间没有其它K线', 'L62 第6段："一般来说，也最好不算一笔"', centers([11, 10, 11, 12, 13, 12])),
        ('图5：中间还有一根独立K线', 'L62 第6段："一笔的最基本的图形"', centers([11, 10, 11, 12, 13, 14, 13])),
        ('新笔：合并后只差 3 根，原始K线够 3 根', '2007-09-18 第4段：不考虑包含，至少 3 根',
         raws([(11.4, 10.6), (10.4, 9.6), (11.4, 10.6), (11.2, 10.8), (12.4, 11.6), (13.4, 12.6), (12.4, 11.6)])),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(16, 5.4), facecolor=C['surface'])
    for k, (ax, (title, src, data)) in enumerate(zip(axes, cases)):
        old, ev_old = run(data)
        new, ev_new = run(data, stroke_mode='new')
        frame(ax, title, 5.9, 16.7, -0.8, len(data) - 0.2)
        bottom, top = old.fractals[0], old.fractals[1]
        shade(ax, old, bottom)
        shade(ax, old, top)
        if k == 3:
            for r in data:
                bar(ax, r.index, r.high, r.low, color=C['raw'], fill=C['raw'], w=0.2, lw=0.8)
            m = old.merged_bars[2]
            ax.add_patch(Rectangle((m.raw_start - 0.4, m.low), m.raw_end - m.raw_start + 0.8, m.high - m.low,
                                   facecolor='none', edgecolor=C['up'], lw=1.4, ls=(0, (3, 2)), zorder=4))
            ax.text((m.raw_start + m.raw_end) / 2 - 0.1, m.high + 0.3, '3 被 2 包含\n合并成一根', ha='center',
                    va='bottom', fontsize=8, color=C['ink2'], linespacing=1.3)
            y = 7.75
            ax.annotate('', xy=(bottom.raw_index + 0.15, y), xytext=(top.raw_index - 0.15, y),
                        arrowprops=dict(arrowstyle='<->', color=C['muted'], lw=1))
            ax.text((bottom.raw_index + top.raw_index) / 2, y - 0.18, '之间原始K线 3 根（2、3、4）', ha='center',
                    va='top', fontsize=8, color=C['ink2'])
        else:
            draw_bars(ax, data)
            if k == 0:
                ax.text(2, 11.55, '共用', ha='center', va='bottom', fontsize=8.5, color=C['ink'])
            if k == 2:
                ax.text(3.05, 11.4, '独立K线', ha='center', va='top', fontsize=8.5, color=C['ink'])
        ax.text(bottom.raw_index, bottom.price - 0.95, '底分型', ha='center', va='top', fontsize=8.5, color=C['down'])
        ax.text(top.raw_index, top.price + 0.95, '顶分型', ha='center', va='bottom', fontsize=8.5, color=C['up'])
        ok = (ev_new if k == 3 else ev_old)[-1].action is StrokeAction.NEW
        ax.plot([bottom.raw_index, top.raw_index], [bottom.price, top.price], color=C['violet'] if ok else C['muted'],
                lw=2.4 if ok else 1.4, ls='-' if ok else (0, (4, 3)), zorder=5)
        mark(ax, bottom)
        mark(ax, top)
        ax.text(-0.6, 16.6, '中间K线序号差 %d' % (top.index - bottom.index), fontsize=8.5, color=C['ink2'], va='top')
        ax.text(-0.6, 5.95, '%s\n旧笔 %s　·　新笔 %s' % (src, verdict(ev_old[-1]), verdict(ev_new[-1])),
                fontsize=8.5, color=C['ink'], va='bottom', linespacing=1.5)
    fig.suptitle('成笔的距离条件：顶、底分型各占三根合并K线（淡红、淡青），旧笔要求中间至少还有一根独立K线',
                 x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    return save(fig, 'step03_rules.png')


# ============================================================================ Step 3：L77 三步骤
STEPS_DATA = walk(13, 11, 12, 10, 12, 11, 15, 14, 17, 13, 16, 13, 18, 16)


def describe(ev, num):
    f, A = ev.fractal, ev.action
    if A is StrokeAction.START:
        return '候选起点（第一个分型）'
    if A is StrokeAction.MOVE_START:
        return '起点移动：比 %d 更%s → 起点改为 %d（步骤二）' % (num[id(ev.replaced)], '高' if f.is_top else '低', num[id(f)])
    if A is StrokeAction.NEW:
        return '成笔：%d → %d（步骤三）' % (num[id(ev.anchor)], num[id(f)])
    if A is StrokeAction.EXTEND:
        return '延伸：比 %d 更%s，终点 %d → %d（步骤二）' % (num[id(ev.replaced)], '高' if f.is_top else '低',
                                                     num[id(ev.replaced)], num[id(f)])
    if ev.reason is IgnoreReason.NOT_BEYOND:
        return '× 不比 %d 更%s（相等保留先出现的，第21段）' % (num[id(ev.anchor)], '高' if f.is_top else '低')
    if ev.reason is IgnoreReason.SHARED_BARS:
        return '× 与 %d 共用K线' % num[id(ev.anchor)]
    if ev.reason is IgnoreReason.NO_INDEPENDENT_BAR:
        return '× 与 %d 之间没有独立K线' % num[id(ev.anchor)]
    return '× ' + ev.reason.label


def step03_steps():
    data = centers(STEPS_DATA)
    an, evs = run(data)
    num = {id(e.fractal): i + 1 for i, e in enumerate(evs)}
    used = {id(f) for f in an.stroke_builder.endpoints}
    fig = plt.figure(figsize=(15, 7.8), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 1, height_ratios=[1.6, 0.72], hspace=0.06, left=0.02, right=0.99, top=0.92, bottom=0.02)
    ax = fig.add_subplot(gs[0])
    frame(ax, '', 8.2, 20.2, -1, len(data))
    draw_bars(ax, data)
    draw_strokes(ax, an.strokes)
    for e in evs:
        mark(ax, e.fractal, used=id(e.fractal) in used, label=str(num[id(e.fractal)]))
    for s in an.strokes:
        ax.text((s.start.raw_index + s.end.raw_index) / 2 + 0.35, (s.start.price + s.end.price) / 2,
                '笔 %s' % '①②③④⑤'[s.index], fontsize=10, color=C['violet'], fontweight='bold', va='center')
    ax.text(-0.8, 19.9, '步骤一：标出所有分型（▼ 顶、▲ 底；× 是最后没有采用的）。步骤二、三：按出现的先后逐个处理——', fontsize=9.5,
            color=C['ink2'], va='top')
    tx = fig.add_subplot(gs[1])
    tx.axis('off')
    lines = ['%2d  %s %-5g  %s' % (num[id(e.fractal)], '顶' if e.fractal.is_top else '底', e.fractal.price,
                                   describe(e, num)) for e in evs]
    half = (len(lines) + 1) // 2
    for col, chunk in enumerate((lines[:half], lines[half:])):
        tx.text(0.01 + 0.5 * col, 0.98, '\n'.join(chunk), transform=tx.transAxes, va='top', ha='left',
                fontsize=10, color=C['ink'], linespacing=1.75)
    fig.suptitle('L77 第17–21段 划分笔的三个步骤（下表每一行都是 StrokeBuilder 对该分型的实际处理）', x=0.01,
                 ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step03_steps.png')


# ============================================================================ Step 3：两个边角情形
def name(f):
    """构造例子里K线 = 中心 ± 0.4，用中心价称呼分型（"底 9""顶 15"）。"""
    return '%g' % round(f.price + 0.4 if f.is_bottom else f.price - 0.4, 6)


def edge_panel(ax, data, an, title, note, note_xy, note_ha='right', removed=None, labels=(), ylim=(7.0, 24.8),
               highlight=None):
    frame(ax, title, ylim[0], ylim[1], -1, len(data))
    draw_bars(ax, data, w=0.5)
    if highlight is not None:
        r = data[highlight]
        bar(ax, r.index, r.high, r.low, color=C['accent2'], w=0.62, lw=2.0, z=4)
    draw_strokes(ax, an.strokes)
    used = {id(f) for f in an.stroke_builder.endpoints}
    for f in an.fractals:
        mark(ax, f, used=id(f) in used, label=name(f) if name(f) in labels else None, fs=8.8)
    if removed is not None:
        ax.plot([removed.start.raw_index, removed.end.raw_index], [removed.start.price, removed.end.price],
                color=C['muted'], lw=1.5, ls=(0, (4, 3)), zorder=4)
        ax.text((removed.start.raw_index + removed.end.raw_index) / 2 + 0.6,
                (removed.start.price + removed.end.price) / 2, '撤销', fontsize=9, color=C['muted'], va='center')
    ax.text(note_xy[0], note_xy[1], note, ha=note_ha, va='top', fontsize=8.8, color=C['ink2'], linespacing=1.55)


def step03_edge_cases():
    fig = plt.figure(figsize=(16, 10.2), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.12, left=0.01, right=0.99, top=0.9, bottom=0.03)

    # ① 撤销：最后一笔 10→15 刚成立，下一根K线的底 9 与 15 共用K线，但跌破了 10
    d1 = centers(walk(14, 20, 10, 15, [9], 12))
    k9 = [r.index for r in d1 if abs((r.high + r.low) / 2 - 9) < 1e-9][0]
    before, _ = run(d1, upto=k9)
    after, ev_after = run(d1)
    d1b = centers(walk(14, 20, 10, 22, [9], 12))
    blocked, _ = run(d1b)
    edge_panel(fig.add_subplot(gs[0, 0]), d1[:k9 + 1], before, '①-a  向上笔 10→15 刚成立（K线 #%d 收盘）' % k9,
               '15 处的顶分型刚被 #%d 确认，\n10→15 是最后一笔（进行中）。' % k9, (k9 + 0.5, 24.4), labels=('10', '15', '20'))
    edge_panel(fig.add_subplot(gs[0, 1]), d1, after, '①-b  下一根K线：底 9 出现',
               '9 与 15 共用K线，成不了笔；\n但 9 已跌破 10→15 的起点 10，\n这一笔"没有完成"（L77 第13段的精神）\n'
               '→ 撤销 10→15，20→10 延伸到 9。', (len(d1) - 0.5, 24.4), removed=ev_after[-1].removed,
               labels=('9', '15', '20'))
    edge_panel(fig.add_subplot(gs[0, 2]), d1b, blocked, '①-c  撤销做不成：前一笔的起点会不是极值',
               '最后一笔 10→22 已越过 20。若撤销，\n20→9 这一笔里有更高的 22，\n起点 20 就不是极值 → 不撤销，9 不采用。',
               (8.0, 24.4), note_ha='left', labels=('9', '10', '20', '22'))

    # ② 终点必须是极值：20 之后的底 15 太近被忽略，后来的底 16 距离够、却不如 15 低
    d2 = centers(walk(14, 10, 20, [15], 18, 16, 17, 14, 15))
    k23 = 23
    off, _ = run(d2, upto=k23, stroke_require_extreme_end=False)
    on_now, _ = run(d2, upto=k23)
    on, _ = run(d2)
    i15 = [f.raw_index for f in on.fractals if f.is_bottom and name(f) == '15'][0]
    lab = ('10', '15', '16', '20', '14')
    edge_panel(fig.add_subplot(gs[1, 0]), d2[:k23 + 1], off, '②-a  不要求极值：K线 #%d 时' % k23,
               '15 离 20 太近（共用K线），不采用；\n16 距离够了，就以 16 成笔——\n可 20→16 里有更低的 15（橙框），\n笔的终点不是极值。',
               (k23 + 0.5, 24.4), labels=lab, highlight=i15)
    edge_panel(fig.add_subplot(gs[1, 1]), d2[:k23 + 1], on_now, '②-b  要求极值（默认）：同一时刻',
               '16 不是 20 以来的最低点\n（之前已有 15），不采用；\n20 之后暂时没有笔，\n最后一笔 10→20 仍在进行。',
               (k23 + 0.5, 24.4), labels=lab, highlight=i15)
    edge_panel(fig.add_subplot(gs[1, 2]), d2, on, '②-c  要求极值：底 14 出现后',
               '14 比 15 低、距离也够 → 20→14，\n终点是这一段的最低点。', (len(d2) - 0.5, 24.4), labels=lab)
    fig.suptitle('两个边角情形（L77 的唯一性证明没有覆盖，2026-10-17 确认）：① 撤销上一笔；② 笔的终点必须是极值'
                 '　　（图中数字是K线的中心价）', x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step03_edge_cases.png')


# ============================================================================ Step 3：L91 笔状态
def step03_l91_states():
    data = centers(walk(12, 10, 16, 11, 17, 15))
    an = ChanAnalyzer()
    states = [an.feed(r).state for r in data]
    fig = plt.figure(figsize=(14, 6.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 0.16], hspace=0.04, left=0.02, right=0.99, top=0.9, bottom=0.1)
    ax = fig.add_subplot(gs[0])
    frame(ax, '', 7.4, 19.4, -1, len(data))
    draw_bars(ax, data, w=0.5)
    draw_strokes(ax, an.strokes)
    for f in an.fractals:
        mark(ax, f, used=f in an.stroke_builder.endpoints)
    band = fig.add_subplot(gs[1], sharex=ax)
    band.set_ylim(0, 1)
    band.set_yticks([])
    for s_ in band.spines.values():
        s_.set_visible(False)
    band.set_facecolor(C['surface'])
    runs, start = [], 0
    for i in range(1, len(states) + 1):
        if i == len(states) or states[i] != states[start]:
            runs.append((start, i - 1, states[start]))
            start = i
    notes = {
        '(1,0)': '顶分型出现\n（构造中）', '(-1,1)': '若此处出底就成笔\n→ 向下笔延伸',
        '(-1,0)': '底分型出现\n（构造中）', '(1,1)': '若此处出顶就成笔\n→ 向上笔延伸',
    }
    for a, b, st in runs:
        if st is None:
            band.add_patch(Rectangle((a - 0.5, 0), b - a + 1, 1, facecolor=C['grid'], edgecolor='none'))
            band.text((a + b) / 2, 0.5, '还没有笔', ha='center', va='center', fontsize=9, color=C['ink2'])
            continue
        key = 'up' if int(st.direction) == 1 else 'down'
        band.add_patch(Rectangle((a - 0.5, 0), b - a + 1, 1, facecolor=C[key], alpha=1.0 if st.phase else 0.32,
                                 edgecolor=C['surface'], lw=1.5))
        band.text((a + b) / 2, 0.5, st.code, ha='center', va='center', fontsize=9.5,
                  color='white' if st.phase else C['ink'], fontweight='bold')
        ax.axvline(a - 0.5, color=C['muted'], lw=0.8, ls=':', zorder=0)
        ax.text(a - 0.35, 18.0 if st.phase else 19.2, '#%d  %s' % (a, notes[st.code]), fontsize=8.3, color=C['ink2'],
                va='top', ha='left', linespacing=1.35)
    band.set_xlim(-1, len(data))
    band.set_xticks(range(0, len(data), 2))
    band.tick_params(axis='x', colors=C['muted'], labelsize=8, length=0)
    band.set_xlabel('原始K线序号（状态 = 这根K线收盘后的状态）', fontsize=8.5, color=C['ink2'])
    fig.suptitle('L91 笔状态在一个锯齿走势上的变化：(1,0) → (-1,1) → (-1,0) → (1,1) → (1,0)（第11段的连接规则）',
                 x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step03_l91_states.png')


# ============================================================================ Step 4：构造用的工具
class Pt:
    """笔端点（只带线段划分要用的属性）。同 tests/_helpers.Pt。"""
    __slots__ = ('price', 'is_top', 'index', 'raw_index', 'time')

    def __init__(self, i, price, is_top):
        self.price, self.is_top, self.index, self.raw_index, self.time = float(price), is_top, i, i, i

    @property
    def is_bottom(self):
        return not self.is_top


def pts(*prices):
    first_top = prices[1] < prices[0]
    return [Pt(i, p, (i % 2 == 0) == first_top) for i, p in enumerate(prices)]


def segment(prices, **cfg):
    from chanlun_oop import SegmentBuilder
    b = SegmentBuilder(ChanConfig(**cfg))
    return b.process(pts(*prices), permanent=len(prices) - 1), b


SEG_STYLE = {'confirmed': dict(ls='-', lw=3.4), 'ended': dict(ls=(0, (6, 3)), lw=3.2), 'open': dict(ls=(0, (1.4, 2.6)), lw=3.0)}
FEAT = C['accent']          # 特征序列（第一序列）
FEAT2 = C['accent2']        # 第二特征序列


def draw_points(ax, prices, labels=True, upto=None, fs=8.6):
    """笔：端点之间的折线（横轴 = 端点序号）。"""
    n = len(prices) if upto is None else upto + 1
    ax.plot(range(n), prices[:n], color=C['violet'], lw=1.5, zorder=4, solid_joinstyle='round')
    for i in range(n):
        top = i + 1 < len(prices) and prices[i] > prices[i + 1] or (i + 1 == len(prices) and prices[i] > prices[i - 1])
        ax.plot([i], [prices[i]], marker='o', markersize=3.6, color=C['violet'], zorder=5)
        if labels:
            ax.text(i, prices[i] + (0.75 if top else -0.75), '%g' % prices[i], ha='center',
                    va='bottom' if top else 'top', fontsize=fs, color=C['ink2'], zorder=6)


def draw_segs(ax, segs, prices):
    for sg in segs:
        st = SEG_STYLE[sg.status.value]
        ax.plot([sg.start_at, sg.end_at], [prices[sg.start_at], prices[sg.end_at]], color=C['ink'], ls=st['ls'],
                lw=st['lw'], zorder=3, solid_capstyle='round', alpha=0.88)


def feature_boxes(ax, prices, s, e, d, color, labels=None, alpha=0.13):
    """线段 [s → e]（方向 d）里的特征元素：与线段反向的笔，画成横跨这一笔的方框。"""
    out = []
    for j, i in enumerate(range(s + 1, e, 2)):
        lo, hi = sorted((prices[i], prices[i + 1]))
        ax.add_patch(Rectangle((i, lo), 1, hi - lo, facecolor=color, alpha=alpha, edgecolor='none', zorder=1))
        ax.add_patch(Rectangle((i, lo), 1, hi - lo, facecolor='none', edgecolor=color, lw=1.0, zorder=2))
        if labels:
            ax.text(i + 0.5, hi + 0.35, labels[j] if j < len(labels) else '', ha='center', va='bottom', fontsize=8.4,
                    color=color, fontweight='bold')
        out.append((lo, hi, i))
    return out


def seq_panel(ax, elems, title, ylo, yhi, marks=None, gap_between=None, merged=None, color=FEAT, note=None,
              note_xy=(0.02, 0.97)):
    """特征序列画成一串K线（一个元素一格）。marks：{序号: 标签}；gap_between：(i, j) 两元素之间画缺口带；
    merged：{序号: (合并前的元素列表)}，合并前的画淡框。"""
    frame(ax, title, ylo, yhi, -0.8, max(4, len(elems)) - 0.2)
    for k, (lo, hi) in enumerate(elems):
        if merged and k in merged:
            for (a, b) in merged[k]:
                ax.add_patch(Rectangle((k - 0.22, a), 0.44, b - a, facecolor='none', edgecolor=C['muted'], lw=1.0,
                                       ls=(0, (3, 2)), zorder=2))
        lab = (marks or {}).get(k)
        ax.add_patch(Rectangle((k - 0.25, lo), 0.5, hi - lo, facecolor=color if lab else 'none',
                               alpha=0.18 if lab else 1, edgecolor='none', zorder=2))
        ax.add_patch(Rectangle((k - 0.25, lo), 0.5, hi - lo, facecolor='none', edgecolor=color,
                               lw=2.0 if lab else 1.2, zorder=3))
        ax.text(k, lo - 0.45, '[%g, %g]' % (lo, hi), ha='center', va='top', fontsize=8.2, color=C['ink2'])
        if lab:
            ax.text(k, hi + 0.4, lab, ha='center', va='bottom', fontsize=9, color=color, fontweight='bold')
    if gap_between:
        i, j = gap_between
        lo, hi = elems[i][1], elems[j][0]
        ax.add_patch(Rectangle((i + 0.25, lo), j - i - 0.5, hi - lo, facecolor=C['accent2'], alpha=0.22,
                               edgecolor='none', zorder=1))
        ax.text((i + j) / 2, (lo + hi) / 2, '缺口', ha='center', va='center', fontsize=8.6, color=C['accent2'],
                fontweight='bold')
    if note:
        ax.text(note_xy[0], note_xy[1], note, transform=ax.transAxes, ha='left', va='top', fontsize=8.8,
                color=C['ink'], linespacing=1.55)


def elems_before(prices, s, peak, d):
    """转折点之前的特征元素（与线段反向的笔）。"""
    return [tuple(sorted((prices[i], prices[i + 1]))) for i in range(s + 1, peak, 2)]


# ============================================================================ Step 4：两种情况
def step04_two_cases():
    fig = plt.figure(figsize=(16, 10.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1], hspace=0.28, wspace=0.1, left=0.02, right=0.99, top=0.9,
                          bottom=0.03)
    # 第一种情况
    P1 = [10, 20, 15, 25, 18, 30, 22, 27, 19]
    segs, _ = segment(P1)
    info = segs[0].end_info
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, '第一种情况（L67 第7段）：向上线段，特征序列 = 其中的向下笔', 7, 35, -0.6, len(P1) - 0.2)
    feature_boxes(ax, P1, 0, 9, 1, FEAT, ['X1', 'X2', 'X3', 'X4'])
    draw_segs(ax, segs, P1)
    draw_points(ax, P1)
    ax.text(5, 32.4, 'T（转折点）', ha='center', va='bottom', fontsize=9, color=C['ink'])
    ax.text(0.02, 0.97, '粗实线 = 线段（已确认）　粗点线 = 进行中的下一段\n细线 = 笔；蓝框 = 特征元素（向下笔，当成一根K线）',
            transform=ax.transAxes, va='top', fontsize=8.8, color=C['ink2'], linespacing=1.55)
    ax2 = fig.add_subplot(gs[1, 0])
    seq = elems_before(P1, 0, 5, 1) + [(info.e2.low, info.e2.high), (info.e3.low, info.e3.high)]
    seq_panel(ax2, seq, '特征序列（X1 X2 X3 X4）里的顶分型', 12, 42,
              marks={1: '第一元素', 2: '第二元素', 3: '第三元素'},
              note='第一元素 = T 之前最高的顶出发的一笔 %s；第二元素 = 从 T 出发的第一笔 %s\n'
                   '两者之间没有缺口（%g ≤ %g）；第三元素 %s 高点、低点都更低 → 顶分型成立\n→ 第一种情况，线段在 T=30 结束' % (
                       info.e1.interval(), info.e2.interval(), info.e2.low, info.e1.high, info.e3.interval()))
    # 第二种情况
    P2 = [10, 20, 15, 25, 18, 30, 26, 28, 21, 24, 23, 29]
    segs2, _ = segment(P2)
    a = segs2[0].end_info
    ax = fig.add_subplot(gs[0, 1])
    frame(ax, '第二种情况（L67 第9–10段、L77 第28段）：第一、二元素之间有缺口', 7, 34, -0.6, len(P2) - 0.2)
    feature_boxes(ax, P2, 0, 7, 1, FEAT, ['X1', 'X2', 'X3'])
    ax.add_patch(Rectangle((7, 21), 1, 7, facecolor=FEAT, alpha=0.13, edgecolor=FEAT, lw=1.0, zorder=1))
    ax.text(7.5, 28.35, 'X4', ha='center', va='bottom', fontsize=8.4, color=FEAT, fontweight='bold')
    feature_boxes(ax, P2, 5, 12, -1, FEAT2, ['S1', 'S2', 'S3'], alpha=0.10)
    draw_segs(ax, segs2, P2)
    draw_points(ax, P2)
    ax.text(0.02, 0.97, '蓝框 = 原线段的特征元素（向下笔）\n橙框 = 从 T 开始的反向走势的特征元素（向上笔）',
            transform=ax.transAxes, va='top', fontsize=8.8, color=C['ink2'], linespacing=1.55)
    ax2 = fig.add_subplot(gs[1, 1])
    first = elems_before(P2, 0, 5, 1) + [(a.e2.low, a.e2.high), (a.e3.low, a.e3.high)]
    second = [(e.low, e.high) for e in a.second]
    seq_panel(ax2, first, '原线段的特征序列（左）与第二特征序列（右）', 12, 42,
              marks={1: '一', 2: '二', 3: '三'}, gap_between=(1, 2))
    for k, (lo, hi) in enumerate(second):
        x = len(first) + 0.9 + k
        ax2.add_patch(Rectangle((x - 0.25, lo), 0.5, hi - lo, facecolor=FEAT2, alpha=0.18, edgecolor='none', zorder=2))
        ax2.add_patch(Rectangle((x - 0.25, lo), 0.5, hi - lo, facecolor='none', edgecolor=FEAT2, lw=2.0, zorder=3))
        ax2.text(x, lo - 0.45, '[%g, %g]' % (lo, hi), ha='center', va='top', fontsize=8.2, color=C['ink2'])
        ax2.text(x, hi + 0.4, 'S%d' % (k + 1), ha='center', va='bottom', fontsize=9, color=FEAT2, fontweight='bold')
    ax2.set_xlim(-0.8, len(first) + 3.7)
    ax2.axvline(len(first) + 0.2, color=C['grid'], lw=1)
    ax2.text(0.02, 0.97, '第二元素 %s 与第一元素 %s 之间有缺口 → 光有顶分型还不够，要看 T 之后的反向走势：\n'
                        '它的特征序列 S1 S2 S3 出现底分型（不分情况、不要求封闭缺口）\n'
                        '→ 原线段止于 30，下一段同时止于分型的最低点 %g（两段一起确认）' % (
                            a.e2.interval(), a.e1.interval(), P2[a.next_end]),
             transform=ax2.transAxes, va='top', fontsize=8.8, color=C['ink'], linespacing=1.55)
    fig.suptitle('线段划分的两种情况：把与线段反向的笔当成K线，看它们的顶（底）分型；第一、二元素之间有无缺口决定是哪种情况'
                 '　（横轴：笔端点序号）', x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step04_two_cases.png')


# ============================================================================ Step 4：特征序列的包含
def step04_inclusion():
    fig = plt.figure(figsize=(16, 10.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1], hspace=0.3, wspace=0.1, left=0.02, right=0.99, top=0.9,
                          bottom=0.03)
    # L79：34、56 合并为 36
    P = [30, 20, 25, 10, 22, 14, 19, 16, 21]
    segs, _ = segment(P)
    info = segs[0].end_info
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, 'L79 第24段：转折点之后的 34、56 合并为"36"', 6, 40, -0.6, len(P) - 0.2)
    feature_boxes(ax, P, 0, 9, -1, FEAT, ['12', '34', '56', '78'])
    draw_segs(ax, segs, P)
    draw_points(ax, P)
    ax.text(0.98, 0.97, '向下线段，特征元素是向上笔。\n34 是转折点出发的第一笔（第一种情况的笔破坏），\n'
                        '56 被它包含，同属转折点之后，可以合并（L71 第12段）',
            transform=ax.transAxes, ha='right', va='top', fontsize=8.6, color=C['ink2'], linespacing=1.5)
    ax2 = fig.add_subplot(gs[0, 1])
    seq_panel(ax2, [(info.e1.low, info.e1.high), (info.e2.low, info.e2.high), (info.e3.low, info.e3.high)],
              '标准特征序列：12、36、78 构成底分型', 6, 38, marks={0: '12', 1: '36', 2: '78'},
              merged={1: [(10, 22), (14, 19)]},
              note='34=[10,22] 与 56=[14,19] 合并（向下：取低低）\n→ 36=%s\n78=%s 高点、低点都比 36 高 → 底分型\n'
                   '不合并的话，78 整个落在 34 里，构不成分型' % (info.e2.interval(), info.e3.interval()),
              note_xy=(0.02, 0.97))
    # 2007-09-19 答疑：3 不是待破坏的顶点
    Q = [10, 20, 14, 18, 16, 25, 19, 23, 17]
    segq, _ = segment(Q)
    iq = segq[0].end_info
    ax3 = fig.add_subplot(gs[0, 2])
    frame(ax3, '2007-09-19 答疑：3 没有 1 高，不是待破坏的顶点', 6, 39, -0.6, len(Q) - 0.2)
    feature_boxes(ax3, Q, 0, 9, 1, FEAT, ['12', '34', '56', '78'])
    draw_segs(ax3, segq, Q)
    draw_points(ax3, Q)
    ax3.text(0.02, 0.97, '"对1来说，他的特征段是12，对于5是56，\n对于7是78，12、56、78，就是顶分型"\n'
                         '第一元素取 12=%s（最高的顶出发的一笔），\n56=%s 与它重合 → 第一种情况。\n'
                         '若拿 34=[16,18] 当第一元素，就成了有缺口' % (iq.e1.interval(), iq.e2.interval()),
             transform=ax3.transAxes, ha='left', va='top', fontsize=8.6, color=C['ink'], linespacing=1.5)
    # L81：第二特征序列严格包含——5=7 一段，5 高于 7 三段
    for col, (p7, verdict_) in enumerate(((28, '5 低于 7：S1、S2 包含，合并后构不成底分型 → 一段'),
                                          (25, '5 高于 7：S1 S2 S3 构成底分型 → 三段'))):
        R = [10, 20, 15, 30, 22, 27, 18, p7, 19, 29]
        sr, _ = segment(R)
        ax = fig.add_subplot(gs[1, col])
        frame(ax, 'L81 第3–5段：第二特征序列要考虑包含（7 = %g）' % p7, 7, 43, -0.6, len(R) - 0.2)
        feature_boxes(ax, R, 3, 10, -1, FEAT2, ['S1', 'S2', 'S3'], alpha=0.10)
        draw_segs(ax, sr, R)
        draw_points(ax, R)
        for i, name_ in ((5, '5'), (7, '7')):
            ax.text(i + 0.18, R[i] + 0.2, '(%s)' % name_, fontsize=8.6, color=FEAT2, fontweight='bold')
        ax.text(0.02, 0.97, '向上线段 10→30，第二元素 [22,30] 与第一元素 [15,20] 之间有缺口（第二种情况）\n%s\n'
                            '划分结果：%d 段' % (verdict_, len([s for s in sr if not s.is_open]) + 1),
                transform=ax.transAxes, va='top', fontsize=8.6, color=C['ink'], linespacing=1.5)
    ax = fig.add_subplot(gs[1, 2])
    ax.axis('off')
    ax.text(0.02, 0.95, '为什么第二特征序列必须严格做包含（L78 第20段）：\n\n'
                        '"在第二种情况的第二特征序列中，其方向是和\n原线段一致，包含关系的出现，就意味着原线段\n'
                        '的能量充足，而第二种情况，本来就意味着对原\n线段转折的能量不足，这样一来，当然就必须\n按照包含关系来。"\n\n'
                        '第一种情况则相反：转折点两侧的元素不做包含\n（L71 第12段），"不能用包含关系破坏这种力度\n的呈现"。',
            transform=ax.transAxes, va='top', fontsize=9.2, color=C['ink'], linespacing=1.6)
    fig.suptitle('特征序列的包含处理：只在同一特征序列里做；转折点之后的元素可以合并；第二特征序列严格合并'
                 '　（横轴：笔端点序号）', x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step04_inclusion.png')


# ============================================================================ Step 4：当下过程的特殊情形
def special_panel(ax, prices, cfg, title, note, ylim=(6, 45), labels=None, highlight=None):
    segs, b = segment(prices, **cfg)
    frame(ax, title, ylim[0], ylim[1], -0.6, len(prices) - 0.2)
    draw_segs(ax, segs, prices)
    draw_points(ax, prices)
    if highlight is not None:
        i = highlight
        ax.plot([i], [prices[i]], marker='o', markersize=11, markerfacecolor='none', markeredgecolor=C['accent2'],
                markeredgewidth=2, zorder=7)
    ax.text(0.02, 0.97, note, transform=ax.transAxes, va='top', fontsize=8.6, color=C['ink'], linespacing=1.5)
    return segs, b


def step04_special():
    fig = plt.figure(figsize=(16, 10.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.08, left=0.02, right=0.99, top=0.9, bottom=0.03)
    head = [10, 20, 15, 25, 18, 30, 19, 27, 21, 26, 20]
    special_panel(fig.add_subplot(gs[0, 0]), head, {}, 'L71 第7段 ①：第三笔在第一笔范围内',
                  '30 之后：19、[21,27]（在 [19,30] 里）、[20,26]……\n转折点之后的元素合并成 [21,30]，[20,26] 比它低，\n'
                  '顶分型出现 → 线段暂定在 30 结束（虚线）。\n但下一段的极值还是第一笔的终点 19（不足三笔，\n没成立），所以这个结束只是暂定的。',
                  highlight=6)
    special_panel(fig.add_subplot(gs[0, 1]), head + [31], {}, '②：先破第一笔的开始位置 30',
                  '下一段还没成立，价格先越过了 30\n→ "旧线段只被一笔破坏，接着就延续原来的方向"\n'
                  '→ 暂定的结束被推翻，线段延续到 31。', highlight=11)
    special_panel(fig.add_subplot(gs[0, 2]), head + [28, 18], {}, '③：先破第一笔的结束位置 19',
                  '跌破 19：下一段成立（三笔以上、创新低）\n→ "新的线段显然成立，旧线段还是被破坏了"\n'
                  '→ 线段 10→30 从此固定（依据的笔都确认后就是"已确认"）。', highlight=12)
    L78 = [10, 20, 15, 25, 18, 30, 22, 27, 19, 32, 17, 23, 16]
    sg, b = special_panel(fig.add_subplot(gs[1, 0]), L78, {}, 'L78 第16段（默认）：起点不是最高点',
                          '下一段在 19 成立，10→30 已固定。之后一笔向上\n越过了 30（到 32），但没发展成线段，接着的下跌\n'
                          '破了这一笔的底 19 → 下一段没结束，继续延续，\n它的起点 30 不是段内最高点（段内最高 %g）。' % 32,
                          highlight=9)
    special_panel(fig.add_subplot(gs[1, 1]), L78, {'segment_extreme_endpoints': True},
                  '同一走势，chan_v3 的做法（segment_extreme_endpoints=True）',
                  '不固定：起点被越过就回退，把 32 划给前一段，\n端点始终是段内极值——相当于把 L78 第22段的\n'
                  '标准化提前到划分里做。代价：很久以前的线段\n也可能被改动，所以这个模式不标"已确认"。', highlight=9)
    special_panel(fig.add_subplot(gs[1, 2]), [10, 20, 15, 25, 18, 30, 24, 33, 31], {},
                  'L77 第25段：笔破坏后立即创新高',
                  '30→24 破坏了线段（笔破坏），接着一笔就创新高 33，\n再后一笔 31 根本不触及 [24,30]——\n'
                  '三笔没有重合，构不成线段对线段的破坏，\n也形成不了特征序列的分型 → 仍是一段。', highlight=7)
    fig.suptitle('线段的当下过程：暂定的结束、推翻与确认（L71 第7段、L78 第16–18段、L77 第25段）'
                 '　　粗线：实线已确认 / 虚线已结束 / 点线进行中', x=0.01, ha='left', fontsize=13, color=C['ink'],
                 fontweight='bold')
    return save(fig, 'step04_special.png')


# ============================================================================ Step 5：构造用的工具
class Mv(Move):
    """中枢示意图用的一段走势（同 tests/_helpers.Mv）：两个端点 + 确认程度。"""
    __slots__ = ('index', '_start', '_end', 'status')

    def __init__(self, index, start, end, status):
        self.index, self._start, self._end, self.status = index, start, end, status

    @property
    def start(self):
        return self._start

    @property
    def end(self):
        return self._end

    @property
    def is_confirmed(self):
        return self.status == 'confirmed'

    @property
    def is_open(self):
        return self.status == 'open'


def moves(prices, confirmed=None, last='open'):
    """一串首尾相接的走势（线段），端点价格依次为 prices；前 confirmed 段已确认（默认除最后一段外全部），
    其余已结束；最后一段的状态是 last。"""
    P = pts(*prices)
    n = len(P) - 1
    confirmed = n - 1 if confirmed is None else confirmed
    return [Mv(i, P[i], P[i + 1], last if i == n - 1 else ('confirmed' if i < confirmed else 'ended'))
            for i in range(n)]


MV_STYLE = {'confirmed': dict(ls='-', lw=2.4), 'ended': dict(ls=(0, (6, 3)), lw=2.2),
            'open': dict(ls=(0, (1.2, 2.6)), lw=2.2)}
PIV = C['accent']
PIV_LS = {'confirmed': '-', 'ended': (0, (5, 3)), 'extending': (0, (1.2, 2.4))}


def draw_moves(ax, ms, names=None, x0=0, fs=8.6, skip=(), off=None):
    """线段画成折线（横轴 = 端点序号）：实线已确认、虚线已结束、点线进行中；端点标价格（或 names 给的名字）。"""
    for m in ms:
        st = MV_STYLE[m.status]
        ax.plot([x0 + m.index, x0 + m.index + 1], [m.start.price, m.end.price], color=C['ink'], ls=st['ls'],
                lw=st['lw'], zorder=4, solid_capstyle='round')
    P = [ms[0].start] + [m.end for m in ms]
    lo, hi = ax.get_ylim()
    off = (hi - lo) * 0.025 if off is None else off
    for i, p in enumerate(P):
        ax.plot([x0 + i], [p.price], marker='o', markersize=3.8, color=C['ink'], zorder=5)
        if i in skip:
            continue
        lab = names[i] if names else '%g' % p.price
        ax.text(x0 + i, p.price + (off if p.is_top else -off), lab, ha='center', va='bottom' if p.is_top else 'top',
                fontsize=fs, color=C['ink2'], zorder=6)


def draw_pivot(ax, p, x0=0, color=PIV, gg_dd=False, z=False, zone_labels=True, third=True, ls=None, fs=8.6,
               third_label=True):
    """中枢：[ZD, ZG] 方框从震荡的第一段起点画到最后一段终点；GG / DD 细虚线；Z 走势段半透明粗线；
    第三类买卖点 ▲▼（候选空心）及与 ZG / ZD 比较的虚线。"""
    a, b = x0 + p.first, x0 + p.first + p.count
    lo, hi = ax.get_ylim()
    off = (hi - lo) * 0.045
    h = max(p.zg - p.zd, (hi - lo) * 0.004)
    ax.add_patch(Rectangle((a, p.zd), b - a, h, facecolor=color, alpha=0.13, edgecolor='none', zorder=1))
    ax.add_patch(Rectangle((a, p.zd), b - a, h, facecolor='none', edgecolor=color, lw=1.9,
                           ls=PIV_LS[p.status.value] if ls is None else ls, zorder=3))
    bg = dict(facecolor=C['surface'], edgecolor='none', pad=0.4, alpha=0.85)    # 标签压在走势线上时也看得清
    if zone_labels:
        ax.text(a - 0.1, p.zg, 'ZG %g' % p.zg, ha='right', va='center', fontsize=fs - 0.4, color=color,
                fontweight='bold', bbox=bg, zorder=8)
        if p.zg != p.zd:
            ax.text(a - 0.1, p.zd, 'ZD %g' % p.zd, ha='right', va='center', fontsize=fs - 0.4, color=color,
                    fontweight='bold', bbox=bg, zorder=8)
    if gg_dd:
        for y, nm in ((p.gg, 'GG'), (p.dd, 'DD')):
            ax.plot([a, b], [y, y], color=color, lw=1.0, ls=(0, (2, 2)), zorder=3)
            ax.text(a - 0.1, y, '%s %g' % (nm, y), ha='right', va='center', fontsize=fs - 0.6, color=color, bbox=bg,
                    zorder=8)
    if z:
        for k, m in enumerate(p.z):
            ax.plot([x0 + m.index, x0 + m.index + 1], [m.start.price, m.end.price], color=color, lw=10, alpha=0.25,
                    zorder=2, solid_capstyle='round')
            f = 0.3                                         # 标在这一段靠起点 30% 的地方，避开区间的边
            ax.text(x0 + m.index + f + 0.14, m.start.price + f * (m.end.price - m.start.price), 'Z%d' % (k + 1),
                    ha='left', va='center', fontsize=fs, color=color, fontweight='bold')
    t = p.third
    if third and t is not None:
        buy = t.kind > 0
        cc = C['up'] if buy else C['down']
        xt = x0 + t.back + 1
        ax.plot([b, xt], [t.bound, t.bound], color=cc, lw=1.2, ls=(0, (3, 2)), zorder=3)
        y = t.price - off if buy else t.price + off
        ax.plot([xt], [y], marker='^' if buy else 'v', markersize=11, zorder=7, markeredgewidth=1.8,
                markerfacecolor=C['surface'] if t.is_candidate else cc, markeredgecolor=cc)
        if third_label:
            ax.text(xt, y + (-off * 0.55 if buy else off * 0.55), '%s %g' % ('三买' if buy else '三卖', t.price),
                    ha='center', va='top' if buy else 'bottom', fontsize=fs, color=cc, fontweight='bold', zorder=7)


def note(ax, text, xy=(0.02, 0.97), ha='left', va='top', fs=8.6):
    ax.text(xy[0], xy[1], text, transform=ax.transAxes, ha=ha, va=va, fontsize=fs, color=C['ink'], linespacing=1.55)


# ============================================================================ Step 5：成立、延伸、离开
def step05_definition():
    fig = plt.figure(figsize=(16, 10.8), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.26, wspace=0.08, left=0.02, right=0.99, top=0.9, bottom=0.03)
    # (a) 回升形成
    ms = moves((10, 20, 14, 18), last='ended')
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, '回升形成（上下上，L20 第6段）', 2, 30, -2.2, 4.6)
    draw_moves(ax, ms, ['10 (a2)', '20 (a1=b1)', '14 (b2=c2)', '18 (c1)'])
    draw_pivot(ax, p)
    ax.text(0.5, 15, 'A', fontsize=10, color=C['ink2'], ha='right', fontweight='bold')
    ax.text(1.5, 17.6, 'B', fontsize=10, color=C['ink2'], ha='left', fontweight='bold')
    ax.text(2.5, 15.2, 'C', fontsize=10, color=C['ink2'], ha='right', fontweight='bold')
    note(ax, '三段连续的线段 A、B、C 有重叠，中枢成立（L18 第5段）：\n'
             '[ZD, ZG] = [max(a2, b2, c2), min(a1, b1, c1)]\n'
             '         = [max(10, 14, 14), min(20, 20, 18)] = [%g, %g]\n'
             '回升形成 a1 = b1、b2 = c2，简化为 [max(a2, c2), min(a1, c1)]' % (p.zd, p.zg))
    # (b) 回调形成
    ms = moves((30, 20, 26, 22), last='ended')
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[0, 1])
    frame(ax, '回调形成（下上下）', 12, 40, -2.2, 4.6)
    draw_moves(ax, ms, ['30 (a1)', '20 (a2=b2)', '26 (b1=c1)', '22 (c2)'])
    draw_pivot(ax, p)
    note(ax, '回调形成 a2 = b2、b1 = c1：\n[ZD, ZG] = [max(20, 20, 22), min(30, 26, 26)] = [%g, %g]\n'
             '两种情况里 A、C 的方向就是中枢形成的方向，\n叫 Z 走势段（向上形成的看向上段，反之亦然）' % (p.zd, p.zg),
         xy=(0.98, 0.97), ha='right')
    # (c) 前三段都要完成
    ms = moves((10, 20, 14, 18), last='open')
    assert find_pivots(ms) == []
    ax = fig.add_subplot(gs[0, 2])
    frame(ax, '前三段都要完成（L18 第5段）', 2, 30, -2.2, 4.6)
    draw_moves(ax, ms)
    ax.add_patch(Rectangle((0, 14), 3, 4, facecolor='none', edgecolor=C['muted'], lw=1.4, ls=(0, (3, 3)),
                           hatch='///', zorder=1))
    ax.plot([2, 3.6], [14, 21.5], color=C['muted'], lw=1.6, ls=(0, (1, 2.5)), zorder=3)
    ax.text(3.62, 21.5, '如果 C 继续涨到 21，\n区间就成了 [14, 20]', fontsize=8.4, color=C['muted'], va='center')
    note(ax, 'C 还在进行（点线）：它的终点还会变，区间也跟着变，\n所以这时还不是中枢——PivotDetector 返回空。\n'
             '"次级别的前三个走势类型都是完成的才构成该级别的\n缠中说禅走势中枢"。C 结束（下一段出现）后才成立')
    # (d) 延伸与 Z 走势段
    ms = moves((30, 20, 25, 18, 26, 19, 23), last='ended')
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[1, 0])
    frame(ax, '延伸：区间不变；Z 走势段与 GG、G、D、DD（L20 第6–7段）', 10, 38, -2.4, 7.9)
    draw_moves(ax, ms)
    draw_pivot(ax, p, gg_dd=True, z=True)
    note(ax, '其后每一段都与 [%g, %g] 有重叠：中枢延伸（中心定理一），\n区间只看前三段（2007-05-21 答疑："后面都是震荡"）。\n'
             'Z 走势段 = 与第一段同向的段（向下的 Z1、Z2、Z3）：\nGG = max(gn) = %g　G = min(gn) = %g　D = max(dn) = %g　DD = min(dn) = %g' % (
                 p.zd, p.zg, p.gg, p.g, p.d, p.dd), fs=8.4)
    # (e) 离开与第三类买点
    ms = moves((10, 20, 14, 18, 15, 25, 19, 30))
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[1, 1])
    frame(ax, '离开与第三类买点（L18 中枢定理三、L20 第9段）', 4, 36, -2.2, 7.6)
    draw_moves(ax, ms, skip={6})
    draw_pivot(ax, p)
    ax.text(4.55, 20.5, '离开', fontsize=9, color=C['ink2'], ha='right', fontweight='bold')
    ax.text(5.55, 23.2, '回试', fontsize=9, color=C['ink2'], ha='left', fontweight='bold')
    note(ax, '15→25 的终点在区间之上：离开；紧接着的回试 25→19\n不碰 [%g, %g]，低点 %g > ZG %g → 第三类买点，中枢结束。\n'
             '比的是 ZG，不是 GG（L30 答疑7："关键是中枢，\n而不是围绕中枢的瞬间波动"）' % (p.zd, p.zg, p.third.price, p.zg),
         fs=8.4)
    # (f) 回试回到中枢
    ms = moves((10, 20, 14, 18, 15, 25, 17, 30))
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[1, 2])
    frame(ax, '回试回到中枢：继续延伸', 4, 36, -2.2, 7.6)
    draw_moves(ax, ms)
    draw_pivot(ax, p)
    note(ax, '回试 25→17 碰到了区间（17 ≤ ZG %g）：中枢没有被破坏，\n继续延伸，震荡 %d 段（L18 中枢定理三："不重新回到该\n'
             '中枢内"才是破坏）。17→30 正在离开（点线），\n等它结束，再看下一段回试' % (p.zg, p.count), fs=8.4)
    fig.suptitle('中枢：三段连续线段的重叠（L18 第5段、L20）　横轴：线段端点序号；粗线：实线已确认 / 虚线已结束 / 点线进行中；'
                 '蓝框 = [ZD, ZG]', x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step05_definition.png')


# ============================================================================ Step 5：原文例题
def step05_third_points():
    fig = plt.figure(figsize=(16, 10.8), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.26, wspace=0.08, left=0.02, right=0.99, top=0.9, bottom=0.03)
    # (a) L57
    ms = moves((4087, 4140, 4060, 4122, 4040, 4077, 4015))
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, 'L57 第8段：56 段只到 4077 → 第三类卖点', 3985, 4175, -2.6, 6.6)
    draw_moves(ax, ms, ['1', '2', '3', '4', '5', '6', '7'], skip={5})
    draw_pivot(ax, p)
    note(ax, '12、23、34 构成 1 分钟中枢 [%g, %g]，45 离开，\n56 反抽高点 %g < ZD %g："这就是第三类卖点了"\n'
             '（原图未附端点价格，数字是按原文结论构造的）' % (p.zd, p.zg, p.third.price, p.zd), xy=(0.98, 0.97), ha='right',
         fs=8.4)
    # (b) L54
    names = ['g0', 'd1', 'g1', 'd2', 'g2', 'd3', 'g3', 'd4']
    ms = moves((18.5, 17, 18, 16.2, 17, 15.5, 16.6, 15))
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[0, 1])
    frame(ax, 'L54 第6、9段：g3 是第三类卖点；"一个价位"的中枢', 14.2, 19.6, -2.4, 7.6)
    draw_moves(ax, ms, names, skip={6})
    draw_pivot(ax, p)
    ms2 = moves((17, 18, 16.2, 17, 15.5, 16.6, 15))                  # 从 d1 开始组合
    q = find_pivots(ms2)[0]
    ax.plot([1, 1 + q.count], [q.zg, q.zg], color=C['accent2'], lw=2.4, zorder=3.5)
    ax.text(1 + q.count / 2, q.zg + 0.06, '[d1, g2] = [%g, %g]' % (q.zd, q.zg), ha='center', va='bottom', fontsize=8.2,
            color=C['accent2'], fontweight='bold')
    note(ax, '到 d2 中枢形成，区间 [d1, g1] = [%g, %g]；d1 = g2，d2g2 属于震荡；\n'
             'g2d3 离开，d3g3 碰不到区间 → g3 = %g 是第三类卖点。\n'
             '从 d1 起组合（橙线）："该中枢就是[d1，g2]，也就是一个价位，\n这时候，也并不影响前面关于g3就是第三类卖点的分析"' % (
                 p.zd, p.zg, p.third.price), xy=(0.98, 0.97), ha='right', fs=8.2)
    # (c) L61 至少 5 段：只有 4 段
    ms = moves((10, 20, 15, 30, 22, 35))
    p = find_pivots(ms)[0]
    assert p.third is None
    ax = fig.add_subplot(gs[0, 2])
    frame(ax, 'L61 第9段：第三类买卖点至少要 5 段', 3, 41, -2.2, 6.6)
    draw_moves(ax, ms)
    draw_pivot(ax, p)
    ax.text(4.5, 16.5, '没有回到中枢，\n但不是第三类买点', ha='center', va='top', fontsize=8.6, color=C['muted'])
    note(ax, '形成中枢的第三段 15→30 自己就越出了区间，\n第四段 30→22 不回来：中枢结束，但只有 4 段——\n'
             '"前三段构成中枢，第四段离开中枢，第5段构成\n第三类买卖点"，这里没有单独的离开段')
    # (d) 往前多一段：5 段
    ms = moves((16, 10, 20, 15, 30, 22, 35))
    p = find_pivots(ms)[0]
    ax = fig.add_subplot(gs[1, 0])
    frame(ax, '同一走势，往前多看一段：5 段，第三类买点', 3, 41, -2.2, 7.6)
    draw_moves(ax, ms, skip={5})
    draw_pivot(ax, p)
    note(ax, '加上前面的 16→10：中枢 [%g, %g] 由前三段构成，\n15→30 是第四段（离开），30→22 是第五段（回试），\n'
             '低点 %g > ZG %g → 第三类买点。\n'
             'L54 第6段"如果前面d1>g2，那g2就是第三类卖点"同理' % (p.zd, p.zg, p.third.price, p.zg), fs=8.4)
    # (e) L61 的重新组合
    pr = (4280, 4230, 4270, 4244, 4320, 4285, 4335, 4250, 4280, 4200)
    ms = moves(pr)
    a, b = find_pivots(ms)
    ax = fig.add_subplot(gs[1, 1])
    frame(ax, 'L61 第6、9段：71 是三买；74 是 69-72 的三卖', 4150, 4410, -2.6, 9.9)
    draw_moves(ax, ms, [str(66 + i) for i in range(len(pr))], skip={5, 8})
    draw_pivot(ax, a, third_label=False)
    draw_pivot(ax, b, color=C['violet'], zone_labels=False, third_label=False)
    ax.text(5, a.third.price - 22, '71 三买', ha='center', va='top', fontsize=8.6, color=C['up'], fontweight='bold')
    ax.text(8, b.third.price + 22, '74 三卖', ha='center', va='bottom', fontsize=8.6, color=C['down'],
            fontweight='bold')
    ax.add_patch(Rectangle((4, 4285), 3, 35, facecolor='none', edgecolor=C['muted'], lw=1.2, ls=(0, (2, 2)), zorder=2))
    note(ax, '66-69 中枢 [%g, %g]，69-70 离开，71 回试不回 → 三买。\n'
             '从 70 起组合 70-73（灰虚框）只有 4 段（72-73 自己越出）；按结合律\n往前挪一段：69-72 中枢 [%g, %g]（紫），72-73 离开，\n'
             '74 回抽 %g < ZD → "74点是69-72这个中枢的第三类卖点"' % (a.zd, a.zg, b.zd, b.zg, b.third.price),
         fs=8.2)
    # (f) 当下：候选 → 已结束 → 已确认
    ax = fig.add_subplot(gs[1, 2])
    frame(ax, '当下：候选 → 已结束 → 已确认', 4, 38, -2.2, 27.4)
    base = (10, 20, 14, 18, 15, 25, 19)
    cases = [(moves(base), '回试还在进行\n候选（空心）'),
             (moves(base + (30,), confirmed=5), '回试已结束、未确认\n已结束（框为虚线）'),
             (moves(base + (30, 26)), '回试已确认\n已确认（实线）')]
    for k, (msk, lab) in enumerate(cases):
        x0 = k * 9.2
        draw_moves(ax, msk, x0=x0, fs=7.6, skip={6})
        pk = find_pivots(msk)[0]
        draw_pivot(ax, pk, x0=x0, zone_labels=(k == 0), fs=7.8)
        ax.text(x0 + 3.5, 35.2, lab, ha='center', va='top', fontsize=8.2, color=C['ink2'], linespacing=1.4)
    note(ax, 'ThirdPoint.status：candidate / ended / confirmed；回测只用已确认的', xy=(0.02, 0.03), va='bottom',
         fs=8.2)
    fig.suptitle('第三类买卖点：原文例题（L54、L57、L61）与确认程度　横轴：线段端点序号；▲ 三买 ▼ 三卖（候选空心），'
                 '虚线 = 比较的边界（三买比 ZG，三卖比 ZD）', x=0.01, ha='left', fontsize=13, color=C['ink'],
                 fontweight='bold')
    return save(fig, 'step05_third_points.png')


# ============================================================================ Step 5：前后两个中枢、9 段升级
def step05_relations():
    fig = plt.figure(figsize=(16, 10.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 2, hspace=0.26, wspace=0.08, left=0.02, right=0.99, top=0.9, bottom=0.03)
    base = (20, 15, 18, 16, 25, 21, 24, 22, 30, 27, 35)
    panels = [((0, 0), base, '上涨：后 DD > 前 GG（L20 中心定理二）', 12, 38),
              ((0, 1), tuple(100 - x for x in base), '下跌：后 GG < 前 DD', 62, 88),
              ((1, 0), (22,) + base[1:], '扩张：震荡区间重叠 → 高一级别的中枢（级别延续定理二）', 12, 38)]
    for (r, c), pr, title, ylo, yhi in panels:
        ms = moves(pr)
        P = find_pivots(ms)
        ax = fig.add_subplot(gs[r, c])
        frame(ax, title, ylo, yhi, -2.6, 12.2)
        draw_moves(ax, ms, skip={P[0].back + 1, P[1].back + 1})
        draw_pivot(ax, P[0], gg_dd=True)
        draw_pivot(ax, P[1], gg_dd=True, color=C['violet'])
        a, b = P
        rel = b.relation.label
        if b.relation.value == 'up':
            how = '后 DD %g > 前 GG %g' % (b.dd, a.gg)
        elif b.relation.value == 'down':
            how = '后 GG %g < 前 DD %g' % (b.gg, a.dd)
        else:
            how = '后 DD %g ≤ 前 GG %g，震荡区间有重叠' % (b.dd, a.gg)
        top = b.relation.value != 'down'                     # 下跌的那张左上角被走势占了，说明放在左下角
        note(ax, '前 [DD, GG] = [%g, %g]，后 [DD, GG] = [%g, %g]\n%s → %s%s' % (
            a.dd, a.gg, b.dd, b.gg, how, rel,
            '\n两个中枢之间有第三类买点 %g，但 ZG 判定不保证 GG 不重叠\n（L30 答疑7 的提问正是这种情况）' % a.third.price
            if b.relation.value == 'expand' else ''), xy=(0.02, 0.97) if top else (0.02, 0.03),
            va='top' if top else 'bottom')
    # 9 段升级
    pr = (30, 20, 25, 21, 24, 22, 23.5, 21.5, 24.5, 22.5, 23)
    ms = moves(pr)
    p = find_pivots(ms)[0]
    zone = p.upgrade_zone()
    ax = fig.add_subplot(gs[1, 1])
    frame(ax, '9 段升级（L33 第2段）：3 + 3 + 3', 11.5, 34.5, -2.6, 13.4)
    for k in range(3):
        g = ms[3 * k:3 * k + 3]
        lo, hi = min(m.low for m in g), max(m.high for m in g)
        ax.add_patch(Rectangle((3 * k + 0.08, lo), 2.84, hi - lo, facecolor=C['accent2'], alpha=0.07,
                               edgecolor=C['accent2'], lw=1.0, ls=(0, (3, 2)), zorder=0.5))
        ax.text(3 * k + 1.5, 32.6, '第 %d 组\n[%g, %g]' % (k + 1, lo, hi), ha='center', va='center', fontsize=8.4,
                color=C['accent2'], fontweight='bold', linespacing=1.3)
    draw_moves(ax, ms, fs=8)
    draw_pivot(ax, p)
    for y in zone:
        ax.plot([0, 9], [y, y], color=C['accent2'], lw=2.0, zorder=3.5)
    ax.add_patch(Rectangle((10.7, zone[0]), 0.5, zone[1] - zone[0], facecolor=C['accent2'], alpha=0.25,
                           edgecolor=C['accent2'], lw=2.0, zorder=3.5))
    ax.text(11.35, (zone[0] + zone[1]) / 2, '3+3+3\n区间\n[%g, %g]' % zone, fontsize=8.6, color=C['accent2'],
            fontweight='bold', va='center', linespacing=1.3)
    note(ax, '中枢 [%g, %g] 延伸出 6 段，连同形成中枢的 3 段共 9 段（已完成）：\n"就构成更大级别的中枢了"。'
             '高一级的区间按 3+3+3 组合后重新确定\n（2007-07-31 答疑），每组看成一个高一级的走势：\n'
             '[max(各组低点), min(各组高点)] = [%g, %g]。这里只做标记（Pivot.upgraded），\nStep 6 再组合' % (
                 p.zd, p.zg, zone[0], zone[1]), xy=(0.02, 0.03), va='bottom', fs=8.4)
    fig.suptitle('前后两个中枢的关系与中枢的升级　横轴：线段端点序号；蓝框 = 前一个中枢，紫框 = 后一个中枢，细虚线 = GG / DD',
                 x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    return save(fig, 'step05_relations.png')


# ============================================================================ Step 6：走势类型
TK = {'up': C['up'], 'down': C['down'], 'range': C['muted']}


def trend_of(prices):
    from chanlun_oop.core.trend import TrendTypeBuilder
    ms = moves(prices)
    P = find_pivots(ms)
    b = TrendTypeBuilder()
    b.process(ms, P)
    return ms, P, b


def draw_units(ax, b, labels=True, fs=9, dy=None):
    """走势类型：起点到终点一道半透明粗线（上涨红、下跌青、盘整灰，进行中点线），分界点黑圈；中枢组橙色虚框 [DD, GG]。"""
    lo, hi = ax.get_ylim()
    dy = (hi - lo) * 0.05 if dy is None else dy
    bg = dict(facecolor=C['surface'], edgecolor='none', pad=0.5, alpha=0.85)
    for g in b.groups:
        ax.add_patch(Rectangle((g.start_at, g.dd), g.end_at - g.start_at, g.gg - g.dd, facecolor=C['accent2'],
                               alpha=0.07, edgecolor=C['accent2'], lw=1.3, ls=(0, (4, 3)), zorder=0.6))
        if labels:
            ax.text(g.start_at + 0.1, g.gg + dy * 0.2, '中枢组：%s' % g.label, fontsize=fs - 0.4, color=C['accent2'],
                    fontweight='bold', va='bottom', zorder=8, bbox=bg)
    T = b.trend_types
    for t in T:
        col = TK[t.kind.value]
        ax.plot([t.start_at, t.end_at], [t.start.price, t.end.price], color=col, lw=11,
                alpha=0.30 if t.status.value != 'open' else 0.2, solid_capstyle='round', zorder=2.2)
        if labels:
            xm, ym = (t.start_at + t.end_at) / 2.0, (t.start.price + t.end.price) / 2.0
            up = t.end.price >= t.start.price
            ax.text(xm + (0.35 if up else -0.35), ym + (-dy if up else -dy), '%s #%d' % (t.kind.label, t.index),
                    fontsize=fs, color=col, fontweight='bold', ha='left' if up else 'right', va='top', zorder=8,
                    bbox=bg)
    pts = [(T[0].start_at, T[0].start.price)] + [(t.end_at, t.end.price) for t in T]
    for x, y in pts:
        ax.plot([x], [y], marker='o', markersize=10, markerfacecolor='none', markeredgecolor=C['ink'],
                markeredgewidth=1.8, zorder=6)


def step06_rules():
    fig = plt.figure(figsize=(16, 11.2), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.24, wspace=0.07, left=0.02, right=0.99, top=0.9, bottom=0.03)
    # (a) 上涨 a+A+b+B+c
    ms, P, b = trend_of((10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 35))
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, '上涨：两个依次向上、互不重叠的中枢（L17 第8段、L18 第7段）', 4, 47, -2.4, 11.4)
    draw_moves(ax, ms, skip={10})
    for p in P:
        draw_pivot(ax, p, gg_dd=True, third=False)
    draw_units(ax, b)
    for x, y, nm in ((4.38, 26.5, 'b'), (8.45, 33.5, 'c')):
        ax.text(x, y, nm, fontsize=12, color=C['up'], fontstyle='italic', fontweight='bold', ha='right')
    ax.text(2, 21.6, 'A', fontsize=12, color=PIV, fontweight='bold', ha='center')
    ax.text(6.5, 31.6, 'B', fontsize=12, color=PIV, fontweight='bold', ha='center')
    note(ax, '后一个中枢的 DD %g > 前一个的 GG %g（L20 中心定理二）：上涨。\n'
             '"趋势中的缠中说禅走势中枢之间必须绝对不存在重叠"。\n'
             '起点、终点在极值处（2007-05-21 答疑4：连接点都是高、低点）；\n'
             'A 把进入段也组合进来了（Step 5 从左到右找；L23 答疑25 的方向\n见 TrendType.oriented()）' % (P[1].dd, P[0].gg),
         fs=8.3)
    # (b) 扩张：中枢组
    ms, P, b = trend_of((10, 20, 15, 19, 16, 24, 20, 23, 18, 26, 24))
    ax = fig.add_subplot(gs[0, 1])
    frame(ax, '扩张：相邻两个中枢的震荡区间重叠（L20 走势级别延续定理二）', 4, 42, -2.4, 11.4)
    draw_moves(ax, ms, skip={10})
    for p, col in zip(P, (PIV, C['violet'])):
        draw_pivot(ax, p, gg_dd=True, third=False, color=col, zone_labels=False)
    draw_units(ax, b)
    note(ax, '后一个中枢的 DD %g ≤ 前一个的 GG %g：两个盘整的震荡区间重叠，\n'
             '"更大级别缠中说禅走势中枢产生，当且仅当围绕连续两个同级别\n缠中说禅走势中枢产生的波动区间产生重叠"——中枢组。\n'
             '非同级别分解"不允许盘整+盘整"（L38 第3段）：标准分解里\n合成一段扩张；trend_types 仍保留两个盘整' % (P[1].dd, P[0].gg),
         xy=(0.02, 0.97), fs=8.3)
    # (c) 最后一个中枢的扩张
    ms, P, b = trend_of((10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 35, 38, 29.5, 37, 36))
    ax = fig.add_subplot(gs[0, 2])
    frame(ax, '最后一个中枢的扩张：a~ + A~（L29 第5、12段，L43 第13段）', -8, 47, -2.4, 15.4)
    draw_moves(ax, ms, skip={10})
    for p, col in zip(P, (PIV, PIV, C['violet'])):
        draw_pivot(ax, p, gg_dd=(p.index == 1), third=False, color=col, zone_labels=False)
    draw_units(ax, b)
    note(ax, 'B 向上离开、回试不回 B，可其后的中枢 C 回落到 29.5，\n只碰到 B 的 GG %g、没回到 B 的区间：\n'
             '"只触及最后一个中枢的DD……将把最后一个中枢变成一个级别上的扩展"。\n'
             'B 不属于这段上涨，和 C 一起是中枢组（A~）；a+A+b 只剩一个中枢，\n是盘整（a~）。L43 第13段：a+A+b+B+c+C=a+A+b+（B+c+C）' % P[1].gg,
         xy=(0.98, 0.03), ha='right', va='bottom', fs=8.1)
    # (d) 回到最后一个中枢
    ms, P, b = trend_of((10, 20, 15, 19, 16, 30, 25, 29, 26, 40, 28, 33, 22, 25, 21, 24, 23))
    ax = fig.add_subplot(gs[1, 0])
    frame(ax, '回到最后一个中枢：上涨 + 盘整（L29 第8–9、12段）', 4, 56, -2.4, 17.4)
    draw_moves(ax, ms, skip={15})
    for p, col in zip(P, (PIV, PIV, C['violet'])):
        draw_pivot(ax, p, third=False, color=col, zone_labels=False)
    draw_units(ax, b)
    note(ax, '冲到 40 后又回到 B 的区间（B 延伸，没有向上的离开段）：\n这是 L29 的第二、三种情况——"下跌和盘整都是完成的走势类型"。\n'
             '上涨在 B 震荡里的最高点 40 完成，其后的中枢 C 虽与 B 扩张，\n是下一段（盘整）的中枢', xy=(0.02, 0.97), fs=8.3)
    # (e) V 型顶 → 陷阱式
    ms, P, b = trend_of((10, 20, 15, 19, 16, 30, 25, 29, 26, 50, 40, 45, 41, 44, 30, 35, 28, 33, 20, 25))
    ax = fig.add_subplot(gs[1, 1])
    frame(ax, 'V 型顶：上涨 + 下跌（陷阱式，L16 第3段）', 4, 68, -2.4, 20.4)
    draw_moves(ax, ms, skip={19}, fs=7.8)
    for p, col in zip(P, (PIV, PIV, C['violet'], C['violet'])):
        draw_pivot(ax, p, third=False, color=col, zone_labels=False)
    draw_units(ax, b)
    note(ax, '第三个中枢开始时（50）就是这段上涨的最高点，之后再没有\n更高的点：它属于其后的下跌。L99 第6段："必须保证中枢的确立，\n'
             '在这前提下，可以根据结合律，使得连接中枢的走势保持最完美的\n形态"——连接点放在 50', xy=(0.02, 0.97), fs=8.1)
    # (f) 中枢的确立优先
    ms, P, b = trend_of((10, 20, 15, 19, 16, 30, 25, 40, 26, 35, 32))
    ax = fig.add_subplot(gs[1, 2])
    frame(ax, '中枢的确立优先于极值（L99 第6段）', 4, 56, -2.4, 11.4)
    draw_moves(ax, ms, skip={10})
    for p in P:
        draw_pivot(ax, p, third=False, zone_labels=(p.index == 1))
    draw_units(ax, b)
    t = b.trend_types[0]
    ax.plot([t.high_at], [t.high], marker='o', markersize=17, markerfacecolor='none', markeredgecolor=C['accent2'],
            markeredgewidth=2.4, zorder=7)
    ax.text(t.high_at + 0.3, t.high + 1.2, '段内最高 %g' % t.high, color=C['accent2'], fontsize=9, fontweight='bold')
    note(ax, 'B = 30→25→40→26：最高点 40 在 B 的前三段里。上涨若在 40 结束，\nB 的第三段就不在这段上涨里——中枢没有确立。\n'
             '所以终点是 B 确立之后的最高点 %g，标为"终点不是段内极值"。\n'
             '线段是最小的部件，结合律拆不开它，答疑4 说的"连接点都是\n高、低点"在这里做不到（真实数据里常见，见第5节）' % t.end.price,
         xy=(0.02, 0.97), fs=8.1)
    fig.suptitle('走势类型的标准分解　横轴：线段端点序号；蓝框 = 中枢，半透明粗线 = 走势类型（红上涨、青下跌、灰盘整），'
                 '黑圈 = 分界点（连接点），橙色虚框 = 中枢组 [DD, GG]', x=0.01, ha='left', fontsize=12.5, color=C['ink'],
                 fontweight='bold')
    return save(fig, 'step06_rules.png')


# ============================================================================ 专题 L25：两个中枢的上涨与 MACD
L25_POINTS = [(0, 16.5), (60, 12.0), (85, 15.0), (100, 13.9), (120, 15.4), (138, 14.2), (172, 22.5), (192, 19.6),
              (212, 21.8), (232, 20.0), (268, 23.4), (300, 20.6)]
"""示意图的线段端点（横轴 = K线序号，纵轴 = 价格）。最后一段是"之后"：c 背驰后回到 B。"""


def l25_path(points=L25_POINTS):
    """端点之间用余弦插值连成逐根K线的收盘价（MACD 在它上面算）。"""
    import math
    ys = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for x in range(x0, x1):
            f = (x - x0) / (x1 - x0)
            ys.append(y0 + (y1 - y0) * (0.5 - 0.5 * math.cos(math.pi * f)))
    ys.append(points[-1][1])
    return ys


def topic_l25_schematic():
    """L25 第7段的标准形态：上 = 走势（线段、中枢 A / B、入场点），下 = MACD，按原文的句子逐段标注。"""
    X = [x for x, _ in L25_POINTS]
    ys = l25_path()
    raws = [RawBar(i, i, y, y + 0.04, y - 0.04, y) for i, y in enumerate(ys)]
    m = macd_of(raws)
    ms = moves([p for _, p in L25_POINTS[:-1]])              # c 是最后一段（进行中）；之后那段单独画
    A, B = find_pivots(ms)[:2]
    fig = plt.figure(figsize=(16, 11.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 1, height_ratios=[1.5, 1], hspace=0.12, left=0.05, right=0.99, top=0.91, bottom=0.04)
    ax = fig.add_subplot(gs[0])
    frame(ax, '', 10.6, 25.2, -6, 306)
    ax.plot(range(len(ys)), ys, color=C['raw'], lw=1.0, zorder=2)
    for k, mv in enumerate(ms):
        x0, x1 = X[k], X[k + 1]
        st = MV_STYLE['confirmed' if k < len(ms) - 1 else 'open']
        ax.plot([x0, x1], [mv.start.price, mv.end.price], color=C['ink'], lw=st['lw'], ls=st['ls'], zorder=4,
                solid_capstyle='round')
    ax.plot([X[-2], X[-1]], [L25_POINTS[-2][1], L25_POINTS[-1][1]], color=C['ink'], lw=1.6, ls=(0, (2, 2)), alpha=0.5)
    for p, name, word, col in ((A, 'A', '第一个中枢', PIV), (B, 'B', '第二个中枢', PIV)):
        x0, x1 = X[p.first], X[p.first + p.count]
        ax.add_patch(Rectangle((x0, p.zd), x1 - x0, p.zg - p.zd, facecolor=col, alpha=0.13, edgecolor=col, lw=1.8,
                               zorder=1))
        ax.text(x0 + 1.5, p.zd + 0.08, name, color=col, fontsize=17, fontweight='bold', va='bottom', zorder=6)
        if p is A:
            ax.text(x0 + 1.5, p.zd - 0.15, word, color=col, fontsize=9.5, fontweight='bold', ha='left', va='top')
            ax.text(x1 - 1, p.zd - 0.15, '[ZD, ZG] = [%g, %g]' % (p.zd, p.zg), color=col, fontsize=8.8,
                    ha='right', va='top')
        else:
            ax.text(x1 - 1, p.zg + 0.2, '%s [ZD, ZG] = [%g, %g]' % (word, p.zd, p.zg), color=col, fontsize=8.8,
                    ha='right', va='bottom')
    ax.plot([X[A.first], X[A.first + A.count]], [A.gg, A.gg], color=PIV, lw=1.0, ls=(0, (2, 2)))
    ax.plot([X[B.first], X[B.first + B.count]], [B.dd, B.dd], color=PIV, lw=1.0, ls=(0, (2, 2)))
    ax.text(X[B.first + B.count] + 2, B.dd, 'B 的 DD %g > A 的 GG %g：上涨（L20 中心定理二）' % (B.dd, A.gg),
            fontsize=8.6, color=PIV, va='center')

    def lab(k, text, dx=0, dy=0.0, fs=12):
        x = (X[k] + X[k + 1]) / 2 + dx
        y = (L25_POINTS[k][1] + L25_POINTS[k + 1][1]) / 2 + dy
        ax.text(x, y, text, fontsize=fs, fontweight='bold', style='italic', color=C['ink'], ha='center',
                va='center', bbox=dict(facecolor=C['surface'], edgecolor='none', pad=0.6, alpha=0.85), zorder=6)

    lab(1, 'u1', -6, 0.5)
    lab(2, 'd1', 5, 0.35, 10.5)
    lab(5, 'b', -6, 0.6, 14)
    lab(9, 'c', -6, 0.6, 14)

    def tri(x, y, buy, text, hollow=False, ha='center', dy=0.0):
        cc = C['up'] if buy else C['down']
        yy = y - 0.42 if buy else y + 0.42
        ax.plot([x], [yy], marker='^' if buy else 'v', markersize=12, markerfacecolor=C['surface'] if hollow else cc,
                markeredgecolor=cc, markeredgewidth=1.9, zorder=8)
        ax.text(x, yy + (-0.5 if buy else 0.5) + dy, text, color=cc, fontsize=9.2, fontweight='bold', ha=ha,
                va='top' if buy else 'bottom', linespacing=1.35, zorder=8,
                bbox=dict(facecolor=C['surface'], edgecolor='none', pad=0.5, alpha=0.9))

    ax.text(X[1], L25_POINTS[1][1] - 0.35, '起点 L（下跌结束，\n之前若是下跌趋势的背驰，就是一买）', fontsize=8.6,
            color=C['ink2'], ha='center', va='top', linespacing=1.35)
    cross = m.cross_up(X[1], X[2])
    hold = min(m.dif[X[2]:X[3] + 1])
    tri(X[3], L25_POINTS[3][1], True, '二买\nu1 之后第一次回调的低点（L21 第6段）\n'
                                       '黄白线 u1 里%s0轴、d1 里%s0轴上方（DIF 最低 %.3f）' % (
                                           '上穿' if cross is not None else '没上穿', '停在' if hold >= 0 else '没停在',
                                           hold), ha='left')
    t3 = A.third
    tri(X[A.back + 1], t3.price, True, '三买（第一个中枢）\n回试不回 A 的 ZG %g（L20 第9段）\n'
                                       '"尽量只介入第一个中枢的第三类买点"（L79）' % t3.bound, ha='center')
    ax.plot([X[A.first + A.count], X[A.back + 1]], [t3.bound, t3.bound], color=C['up'], lw=1.1, ls=(0, (3, 2)))
    tri(X[10], L25_POINTS[10][1], False, '一卖（趋势背驰）\nc 创新高，但黄白线 / 柱子面积 / 柱子高度\n'
                                         '有一样弱于 b（L25 第7段）', hollow=True, ha='right')
    ax.annotate('之后回到 B：趋势背驰成立\n（L24 第13段、L25 第5段）', (X[11] - 6, L25_POINTS[11][1] + 0.4),
                xytext=(X[11] - 70, 13.6), fontsize=8.8, color=C['ink2'], ha='left',
                arrowprops=dict(arrowstyle='-|>', color=C['muted'], lw=1.0))
    note(ax, '横轴：K线序号（构造的走势）。粗黑线 = 线段，蓝框 = 中枢 [ZD, ZG]（PivotDetector 算出），虚线 = A 的 GG、B 的 DD；\n'
             '▲ 买点、▼ 卖点（空心 = c 还在走时的候选）。最后一段淡虚线是"之后"：一卖之后回到 B。\n'
             'A 从左边第一组重叠的三段算起，把 L 之前的那段下跌也包进去了：底部构造——从一买到它引出的中枢第一次出现\n'
             '第三类买卖点之前都是底部构造，出三买就是构造完成（L108）。',
         xy=(0.0, 1.0), fs=8.8)

    ax2 = fig.add_subplot(gs[1])
    frame(ax2, '', -0.85, 2.15, -6, 306)
    for i, h in enumerate(m.hist):
        ax2.add_patch(Rectangle((i - 0.4, min(0, h)), 0.8, abs(h), facecolor=C['up'] if h > 0 else C['down'],
                                alpha=0.75 if i <= X[-2] else 0.25, edgecolor='none', zorder=2))
    ax2.plot(range(X[-2] + 1), m.dif[:X[-2] + 1], color=C['ink'], lw=1.5, zorder=4)
    ax2.plot(range(X[-2] + 1), m.dea[:X[-2] + 1], color='#c08f00', lw=1.5, zorder=4)
    ax2.plot(range(X[-2], len(ys)), m.dif[X[-2]:], color=C['ink'], lw=1.2, alpha=0.3)
    ax2.plot(range(X[-2], len(ys)), m.dea[X[-2]:], color='#c08f00', lw=1.2, alpha=0.3)
    ax2.axhline(0, color=C['axis'], lw=1.0)
    fb, fc = m.force(X[5], X[6], 1), m.force(X[9], X[10], 1)
    ax2.plot([fb.dif_at, fc.dif_at], [fb.dif, fc.dif], color=C['accent2'], lw=1.5, ls=(0, (4, 2)), marker='o',
             markersize=6, zorder=6)
    for (a, b), col in (((X[5], X[6]), C['up']), ((X[9], X[10]), C['up']), ((X[6], X[9]), PIV), ((X[1], X[3]), C['violet'])):
        ax2.axvspan(a, b, color=col, alpha=0.07, lw=0, zorder=1)
    cu = m.cross_up(X[1], X[2])
    ax2.plot([cu], [0], marker='o', markersize=7, color=C['violet'], zorder=6)
    say = [
        ((X[1] + X[3]) / 2, 1.55, '第一段：黄白线从0轴下面上穿上来，\n在0轴上方停留的同时，形成第一个中枢，\n同时形成第二类买点', C['violet']),
        ((X[5] + X[6]) / 2, 2.07, 'b：突破第一个中枢，黄白线快速拉起——\n往往是最有力度的一段\n'
                                  '黄白线 %.2f · 红柱面积 %.1f · 最长红柱 %.2f' % (fb.dif, fb.area, fb.height), C['ink']),
        ((X[6] + X[9]) / 2, -0.55, '第二个中枢的形成过程中，\n黄白线逐步回到0轴附近', PIV),
        ((X[9] + X[10]) / 2 + 12, 1.55, 'c：再次突破，黄白线、柱子重复前面的过程，\n但黄白线不创新高 / 柱子面积、高度不过前高——背驰\n'
                                        '黄白线 %.2f · 红柱面积 %.1f · 最长红柱 %.2f' % (fc.dif, fc.area, fc.height), C['down']),
    ]
    for x, y, text, col in say:
        ax2.text(x, y, text, color=col, fontsize=9, ha='center', va='top', linespacing=1.4, zorder=7,
                 bbox=dict(facecolor=C['surface'], edgecolor='none', pad=0.5, alpha=0.9))
    note(ax2, 'MACD(12,26,9)：黑线 DIF（白线）、黄线 DEA，红绿柱 = 2 × (DIF − DEA)；橙色虚线连起 b、c 两段的 DIF 最高点',
         xy=(0.0, 0.02), va='bottom', fs=8.6)
    fig.suptitle('L25 第7段：标准的两个中枢的上涨在 MACD 上的形态——二买、第一个中枢的三买、c 段背驰（一卖）',
                 x=0.01, ha='left', fontsize=13.5, color=C['ink'], fontweight='bold')
    return save(fig, 'topic_l25_schematic.png')


# ============================================================================ Step 7：背驰
class XPt(Pt):
    """端点：index 是端点序号，raw_index 是K线序号 x（背驰按K线序号取 MACD）。"""
    __slots__ = ()

    def __init__(self, i, x, price, is_top):
        super().__init__(i, price, is_top)
        self.raw_index = self.time = x


class XSg(Mv):
    """带笔序号的线段（区间套的笔层要从线段找到里面的笔）。"""
    __slots__ = ('start_at', 'end_at')

    def __init__(self, index, start, end, status, a=None, z=None):
        super().__init__(index, start, end, status)
        self.start_at, self.end_at = a, z


def xpts(points):
    first_top = points[1][1] < points[0][1]
    return [XPt(i, x, p, (i % 2 == 0) == first_top) for i, (x, p) in enumerate(points)]


def split3(points, last=None):
    """把每一段线段拆成三笔（向上：上 0.65、回 0.25、再上到终点；时间 45% / 20% / 35%），给区间套的笔层用。
    last：最后一段自己给出的笔端点（不含起点）。返回笔端点 [(x, 价)] 和每个线段端点在笔端点里的序号。"""
    out, at = [points[0]], [0]
    for k, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
        if last is not None and k == len(points) - 2:
            out += list(last)
        else:
            dx, dy = x1 - x0, y1 - y0
            out += [(x0 + round(dx * 0.45), y0 + dy * 0.65), (x0 + round(dx * 0.65), y0 + dy * 0.4), (x1, y1)]
        at.append(len(out) - 1)
    return out, at


class DvScene:
    """一个构造的走势：端点 (K线序号, 价格) 之间余弦插值成逐根K线的收盘价，在上面真算 MACD(12,26,9)；线段逐段喂给
    PivotDetector、TrendTypeBuilder、DivergenceTracker（与 tests/test_step07_divergence.py 的 feed 相同，最后一段进行中）。
    strokes / at：笔端点和线段端点在其中的序号（区间套的笔层；不给就没有笔层）。ys：另给的收盘价（看当下用）。"""

    def __init__(self, points, strokes=None, at=None, ys=None, macd=None):
        from chanlun_oop.core.bsp import BSPTracker
        from chanlun_oop.core.divergence import DivergenceTracker
        from chanlun_oop.core.pivot import PivotDetector
        from chanlun_oop.core.trend import TrendTypeBuilder
        self.points, self.X = points, [x for x, _ in points]
        self.ys = ys if ys is not None else l25_path(strokes or points)
        self.m = macd if macd is not None else macd_of([RawBar(i, i, y, y + 0.04, y - 0.04, y)
                                                        for i, y in enumerate(self.ys)])
        P = xpts(points)
        S = xpts(strokes) if strokes else []
        self.S = [Mv(i, S[i], S[i + 1], 'confirmed') for i in range(len(S) - 1)]
        self.det, self.tb = PivotDetector(), TrendTypeBuilder()
        self.tr = DivergenceTracker(macd=self.m, inner_macd=self.m)
        self.bt = BSPTracker()                                     # Step 8 买卖点（Step 7 的图不用它）
        M, self.evs, self.bevs = [], [], []
        for i in range(len(P) - 1):
            if M:
                g = M[-1]
                M[-1] = XSg(g.index, g.start, g.end, 'confirmed', g.start_at, g.end_at)
            M.append(XSg(i, P[i], P[i + 1], 'open', at[i] if at else None, at[i + 1] if at else None))
            self.det.update(M, self.X[i + 1])
            self.tb.update(M, self.det.pivots, self.X[i + 1])
            sk = self.S[:at[i + 1]] if at else []
            ev = self.tr.update(M, sk, self.det.pivots, self.tb.trend_types, self.X[i + 1]).event
            self.evs.append(ev)
            self.bevs.append(self.bt.update(M, self.det.pivots, self.tr, ev, self.X[i + 1]).event)
        self.M = M

    @property
    def pivots(self):
        return self.det.pivots

    def record(self, pivot=None):
        """中枢 pivot（默认最后一个）最后一次离开的记录。"""
        k = len(self.pivots) - 1 if pivot is None else pivot
        return [r for r in self.tr.records if r.pivot.index == k][-1]


DVB, DVC = C['violet'], C['accent2']           # b、c 的颜色（与回放页面的笔色、第二特征序列色相同）
DVC2 = '#c4621e'                               # 背驰段只有一样弱：深一点的橙
DEA_C = '#c08f00'
ST_TEXT = {'watch': '还没创新高', 'candidate': '背驰段', 'denied': '不成立'}
ST_COL = {'watch': C['ink2'], 'candidate': DVC, 'denied': C['down']}
LAYER_WORD = {0: '中枢层', 1: '线段层', 2: '笔层'}
LEG_NAME = {0: ('b', 'c'), 1: ('$b_2$', '$c_2$'), 2: ('$b_3$', '$c_3$')}      # 下标 = 第几层（与回放页面相同）


def dv_bg(alpha=0.88):
    return dict(facecolor=C['surface'], edgecolor='none', pad=0.35, alpha=alpha)


def dv_price(ax, sc, title, ylim, xlim, upto=None, labels=True, piv_names='AB', gg=False, label_dx=1.5):
    """价格：逐根收盘价（灰）、线段（粗黑，最后一段点线）、中枢 [ZD, ZG]（蓝框）。"""
    frame(ax, title, ylim[0], ylim[1], xlim[0], xlim[1])
    n = len(sc.ys) if upto is None else upto + 1
    ax.plot(range(n), sc.ys[:n], color=C['raw'], lw=0.9, zorder=2)
    for g in sc.M:
        st = MV_STYLE[g.status]
        ax.plot([g.start.raw_index, g.end.raw_index], [g.start.price, g.end.price], color=C['ink'], ls=st['ls'],
                lw=st['lw'] * 0.8, zorder=4, solid_capstyle='round')
    for k, p in enumerate(sc.pivots):
        a, b = sc.X[p.first], sc.X[p.first + p.count]
        ax.add_patch(Rectangle((a, p.zd), b - a, p.zg - p.zd, facecolor=PIV, alpha=0.12, edgecolor=PIV, lw=1.6,
                               zorder=1))
        if gg:
            for y in (p.gg, p.dd):
                ax.plot([a, b], [y, y], color=PIV, lw=0.9, ls=(0, (2, 2)), zorder=1)
        if labels and k < len(piv_names):
            ax.text(a + label_dx, p.zg + (ylim[1] - ylim[0]) * 0.012, piv_names[k], color=PIV, fontsize=12,
                    fontweight='bold', va='bottom', zorder=6)


def dv_leg(ax, leg, col, text, dx=0.0, dy=0.0, lw=9, fs=12, alpha=0.3, frac=0.5, ha='center'):
    ax.plot([leg.start.raw_index, leg.end.raw_index], [leg.start.price, leg.end.price], color=col, lw=lw,
            alpha=alpha, solid_capstyle='round', zorder=3)
    if text:
        x = leg.start.raw_index + (leg.end.raw_index - leg.start.raw_index) * frac + dx
        y = leg.start.price + (leg.end.price - leg.start.price) * frac + dy
        ax.text(x, y, text, color=col, fontsize=fs, fontweight='bold', style='italic', ha=ha, va='center', zorder=7,
                bbox=dv_bg(0.8))


def dv_before(ax, cp, x1=None, fs=8):
    """"此前极值"：c 要超过它才算创新高（新低）。"""
    up = cp.c.direction > 0
    x0 = cp.b.end.raw_index if cp.layer == 0 else cp.b.start.raw_index
    x1 = cp.c.end.raw_index + 4 if x1 is None else x1
    ax.plot([x0, x1], [cp.before, cp.before], color=C['ink2'], lw=1.0, ls=(0, (4, 3)), zorder=3)
    ax.text(x1 + 1, cp.before, '此前%s %g' % ('最高' if up else '最低', cp.before), fontsize=fs, color=C['ink2'],
            va='center', ha='left', zorder=7, bbox=dv_bg())


def dv_macd(ax, sc, ylim, xlim, upto=None):
    frame(ax, '', ylim[0], ylim[1], xlim[0], xlim[1])
    m = sc.m
    n = len(m.hist) if upto is None else upto + 1
    for i, h in enumerate(m.hist):
        ax.add_patch(Rectangle((i - 0.42, min(0, h)), 0.84, abs(h), facecolor=C['up'] if h > 0 else C['down'],
                               alpha=0.7 if i < n else 0.18, edgecolor='none', zorder=2))
    ax.plot(range(n), m.dif[:n], color=C['ink'], lw=1.2, zorder=4)
    ax.plot(range(n), m.dea[:n], color=DEA_C, lw=1.2, zorder=4)
    if n < len(m.dif):
        ax.plot(range(n - 1, len(m.dif)), m.dif[n - 1:], color=C['ink'], lw=1.0, alpha=0.25, zorder=4)
        ax.plot(range(n - 1, len(m.dea)), m.dea[n - 1:], color=DEA_C, lw=1.0, alpha=0.25, zorder=4)
    ax.axhline(0, color=C['axis'], lw=0.9, zorder=3)


def m3(x):
    return '%.3g' % x


def dv_forces(ax, cp, yb, yc, fs=8.1, xb=None, xc=None, long=False, spans=True, ha='center'):
    """MACD 上 b、c 两段的范围（淡色）与力度：黄白线极值、柱子面积、最长柱子；✓ = c 弱于 b。"""
    up = cp.c.direction > 0
    if spans:
        for leg, col in ((cp.b, DVB), (cp.c, DVC)):
            ax.axvspan(leg.start.raw_index, leg.end.raw_index, color=col, alpha=0.09, lw=0, zorder=1)
    fb, fc = cp.fb, cp.fc
    ax.plot([fb.dif_at, fc.dif_at], [fb.dif, fc.dif], color=DVC, lw=1.3, ls=(0, (4, 2)), marker='o', markersize=4.5,
            zorder=6)
    ok = ['✓' if k else '×' for k in cp.weaker]
    if long:
        tb = 'b：黄白线 %s · %s面积 %s · 最长 %s' % (m3(fb.dif), '红柱' if up else '绿柱', m3(fb.area), m3(fb.height))
        tc = 'c：黄白线 %s %s · 面积 %s %s · 最长 %s %s' % (m3(fc.dif), ok[0], m3(fc.area), ok[1], m3(fc.height), ok[2])
    else:
        tb = 'b：%s · %s · %s' % (m3(fb.dif), m3(fb.area), m3(fb.height))
        tc = 'c：%s %s · %s %s · %s %s' % (m3(fc.dif), ok[0], m3(fc.area), ok[1], m3(fc.height), ok[2])
    xb = (cp.b.start.raw_index + cp.b.end.raw_index) / 2 if xb is None else xb
    xc = (cp.c.start.raw_index + cp.c.end.raw_index) / 2 if xc is None else xc
    ax.text(xb, yb, tb, fontsize=fs, color=DVB, ha=ha, va='center', zorder=7, bbox=dv_bg(), fontweight='bold')
    ax.text(xc, yc, tc, fontsize=fs, color=DVC, ha=ha, va='center', zorder=7, bbox=dv_bg(), fontweight='bold')


def dv_zero(ax, cp, B, text_xy, ha='left'):
    """B 期间黄白线最接近 0 轴的点（L24 第6段；L33 答疑19）。"""
    z0 = cp.b.end.raw_index if cp.b.stop > B.first else B.start.raw_index
    ax.axvspan(z0, B.end.raw_index, color=PIV, alpha=0.07, lw=0, zorder=1)
    ax.annotate('B：DIF 最低 %s %s 0.3×%s %s' % (m3(cp.zero), '≤' if cp.zero_ok else '>', m3(cp.fb.dif),
                                               '✓' if cp.zero_ok else '×'),
                (cp.zero_at, cp.zero), xytext=text_xy, textcoords='data', fontsize=8, color=PIV, ha=ha,
                va='center', zorder=7, bbox=dv_bg(), arrowprops=dict(arrowstyle='-|>', color=PIV, lw=0.9))


def grade_text(cp):
    if cp.state.value != 'candidate':
        return ''
    return '（%s）' % ('黄白线、面积都弱' if cp.weaker[0] and cp.weaker[1] else
                      '只有黄白线弱' if cp.weaker[0] else '只有面积弱')


def dv_verdict(ax, cp, xy=(0.985, 0.035), ha='right', va='bottom', extra='', fs=8.4):
    """程序给出的判断（种类 · 状态 · 哪样弱）与理由。"""
    col = ST_COL[cp.state.value]
    txt = '%s · %s%s' % (cp.kind.label, ST_TEXT[cp.state.value], grade_text(cp)) + ('\n' + extra if extra else '')
    ax.text(xy[0], xy[1], txt, transform=ax.transAxes, ha=ha, va=va, fontsize=fs, color=C['ink'], zorder=9,
            linespacing=1.5, bbox=dict(facecolor=C['surface'], edgecolor=col, lw=1.4, boxstyle='round,pad=0.45'))


def dv_cell(fig, cell, ratio=(1.6, 1)):
    g = cell.subgridspec(2, 1, height_ratios=ratio, hspace=0.04)
    return fig.add_subplot(g[0]), fig.add_subplot(g[1])


def third_mark(ax, sc, B, fs=8):
    t = B.third
    if t is None:
        return
    x = sc.X[t.back + 1]
    ax.plot([x], [t.price - 1.1], marker='^', markersize=8.5, color=C['up'], zorder=8)
    ax.text(x, t.price - 2.0, '三买 %g' % t.price, color=C['up'], fontsize=fs, ha='center', va='top',
            fontweight='bold', zorder=8, bbox=dv_bg(0.8))


DV_BASE = [(0, 10), (30, 20), (45, 15), (60, 19), (75, 16)]                 # a + A：A = [15, 19]
DV_B = [(95, 30), (110, 25), (125, 29), (140, 26)]                         # b = 16→30；B = [26, 29]，GG 30
DV_TREND = DV_BASE + DV_B + [(160, 34), (170, 31), (190, 35)]              # c = 26→34→31→35，含 B 的三买 31
DV_RANGE = [(0, 14), (15, 10), (35, 20), (50, 15), (65, 19), (80, 16), (110, 22)]
DV_NOTHIRD = DV_BASE + DV_B + [(170, 33)]
DV_ZERO = DV_BASE + [(95, 30), (99, 25), (103, 29), (107, 26), (127, 34), (137, 31), (157, 35)]
DV_GROW = DV_BASE + DV_B + [(185, 46)]                                    # c 一路走出来：看当下的三种状态


def step07_rules():
    """比较哪两段、趋势背驰与盘整背驰、当下的三种状态——每个判断都由 DivergenceTracker 在真算的 MACD 上给出。"""
    fig = plt.figure(figsize=(16, 12.8), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.17, wspace=0.07, left=0.02, right=0.99, top=0.9, bottom=0.03)
    xl, yl = (-8, 222), (6.5, 39)
    # (a) 趋势背驰
    sc = DvScene(DV_TREND)
    cp, B = sc.record().last, sc.pivots[1]
    ax, ax2 = dv_cell(fig, gs[0, 0])
    dv_price(ax, sc, '趋势背驰：a+A+b+B+c（L37 第3–5段）', yl, xl)
    dv_leg(ax, cp.b, DVB, 'b', dx=-8, dy=1.0)
    dv_leg(ax, cp.c, DVC, 'c', dx=-8, dy=2.4)
    dv_before(ax, cp)
    third_mark(ax, sc, B)
    dv_verdict(ax, cp, extra='上涨，B 是最后一个中枢 ✓\nc 含 B 的第三类买点 ✓　创新高 ✓\nB 把黄白线拉回 0 轴附近 ✓')
    dv_macd(ax2, sc, (-1.25, 4.4), xl)
    dv_forces(ax2, cp, 3.95, 2.45)
    dv_zero(ax2, cp, B, (118, -0.85))
    # (b) 盘整背驰
    sc = DvScene(DV_RANGE)
    cp, B = sc.record().last, sc.pivots[0]
    ax, ax2 = dv_cell(fig, gs[0, 1])
    xl2 = (-8, 150)
    dv_price(ax, sc, '盘整背驰：只有一个中枢（L37 第3段、L24 第10段）', (6.5, 25.0), xl2, piv_names='B')
    dv_leg(ax, cp.b, DVB, 'b', dx=-6, dy=0.6)
    dv_leg(ax, cp.c, DVC, 'c', dx=-5, dy=1.0)
    dv_before(ax, cp)
    dv_verdict(ax, cp, extra='"没有趋势，没有背驰"：c 对 b 只算盘整背驰\nb 是 Step 5 的中枢的第一段：向上走势里的中枢\n'
                             '是下-上-下（L23 答疑25），比较时把它拆出来')
    dv_macd(ax2, sc, (-1.05, 3.1), xl2)
    dv_forces(ax2, cp, 2.8, 1.62)
    dv_zero(ax2, cp, B, (84, -0.72))
    # (c) c 还没有第三类买点
    sc = DvScene(DV_NOTHIRD)
    cp, B = sc.record().last, sc.pivots[1]
    ax, ax2 = dv_cell(fig, gs[0, 2])
    dv_price(ax, sc, 'c 还没有第三类买点：按盘整背驰（L37 第4段）', yl, xl)
    dv_leg(ax, cp.b, DVB, 'b', dx=-8, dy=1.0)
    dv_leg(ax, cp.c, DVC, 'c', dx=-8, dy=1.8)
    dv_before(ax, cp)
    ax.plot([170, 180, 202], [33, 31, 35.5], color=C['muted'], lw=1.4, ls=(0, (1.2, 2.4)), zorder=3)
    ax.text(203, 36.2, '如果回试不回 B、再创新高：\nc 含三买，改为趋势背驰', fontsize=7.8, color=C['ink2'], va='bottom',
            ha='right', zorder=7, bbox=dv_bg())
    dv_verdict(ax, cp, extra='上涨 ✓　创新高 ✓　c 只有离开段、没有三买 ×：\n"可以看成是B中枢的小级别波动，\n完全可以用盘整背驰来处理"')
    dv_macd(ax2, sc, (-1.25, 4.4), xl)
    dv_forces(ax2, cp, 3.95, 2.25)
    # (d) B 没有把黄白线拉回 0 轴
    sc = DvScene(DV_ZERO)
    cp, B = sc.record().last, sc.pivots[1]
    ax, ax2 = dv_cell(fig, gs[1, 0])
    xl4 = (-8, 190)
    dv_price(ax, sc, 'B 没把黄白线拉回 0 轴：按盘整背驰（L24 第6段）', yl, xl4)
    dv_leg(ax, cp.b, DVB, 'b', dx=-8, dy=1.0)
    dv_leg(ax, cp.c, DVC, 'c', dx=-8, dy=2.4)
    dv_before(ax, cp)
    third_mark(ax, sc, B)
    dv_verdict(ax, cp, extra='上涨 ✓　c 含三买 ✓　创新高 ✓\nB 太短，黄白线停在 0 轴上方 ×（L33 答疑19：\n"背驰必须有MACD明显的回拉0轴"）')
    dv_macd(ax2, sc, (-1.25, 4.4), xl4)
    dv_forces(ax2, cp, 3.95, 2.75)
    dv_zero(ax2, cp, B, (116, -0.85))
    # (e) 当下：同一段 c 走出来的过程
    dv_grow(fig, gs[1, 1:])
    fig.suptitle('背驰：中枢的离开 c 对同向的进入 b（L61 第5段、L33 第7段、L24 第5段）　横轴：K线序号（构造的走势，MACD(12,26,9) '
                 '真算）；判断都由 DivergenceTracker 给出', x=0.01, y=0.985, ha='left', fontsize=12.3, color=C['ink'],
                 fontweight='bold')
    fig.text(0.01, 0.944, '上：灰线 = 收盘价，粗黑线 = 线段（点线 = 进行中），蓝框 = 中枢 [ZD, ZG]，淡紫 = b，淡橙 = c，虚线 = c 要超过的此前极值。'
                          '下：MACD——黑线 DIF（黄白线的白线）、黄线 DEA、红绿柱；\n淡紫 / 淡橙 / 淡蓝 = b / c / B 的范围，橙色虚线连起 b、c 的黄白线极值；'
                          '力度依次是 黄白线极值 · 柱子面积 · 最长柱子，✓ = c 弱于 b（黄白线、面积有一样弱就是背驰段，L27 第3段）',
             fontsize=9.2, color=C['ink2'], va='center', linespacing=1.55)
    return save(fig, 'step07_rules.png')


def grow_timeline(points):
    """c（最后一段）每走一根K线的当下判断：[(K线序号, 价, 状态, 弱的项数, 比较)]。"""
    full = DvScene(points)
    x0, x1 = points[-2][0], points[-1][0]
    out = []
    for t in range(x0 + 1, x1 + 1):
        sc = DvScene(points[:-1] + [(t, full.ys[t])], ys=full.ys, macd=full.m)
        r = sc.tr.records[-1]
        if r.pivot.index != len(full.pivots) - 1 or r.last is None:
            continue                                    # c 还没离开 B 的区间
        cp = r.last
        out.append((t, full.ys[t], cp.state.value, cp.grade, cp))
    return full, out


def dv_grow(fig, cell):
    full, tl = grow_timeline(DV_GROW)
    ax, ax2 = dv_cell(fig, cell)
    xl = (-8, 236)
    dv_price(ax, full, '当下：c 还在走时先假设是背驰段，力度一超过 b 就不成立（L61 第5–6段）', (6.5, 49), xl)
    cp = tl[-1][4]
    dv_leg(ax, cp.b, DVB, 'b', dx=-7, dy=1.4)
    phase_col = {('watch', 2): C['muted'], ('candidate', 2): DVC, ('candidate', 1): DVC2, ('denied', 0): C['down']}
    runs = []
    for t, y, st, gr, c_ in tl:
        key = (st, 2 if st == 'watch' else gr)
        if runs and runs[-1][0] == key:
            runs[-1][2] = t
        else:
            runs.append([key, t, t, c_])
    prev = cp.c.start.raw_index
    for key, a, z, c_ in runs:                          # c 按当下状态分段上色
        xs = list(range(prev, z + 1))
        ax.plot(xs, [full.ys[x] for x in xs], color=phase_col[key], lw=8, alpha=0.5, solid_capstyle='butt', zorder=3)
        prev = z
    dv_before(ax, cp, x1=cp.c.end.raw_index + 3)
    texts = {('watch', 2): '还没创新高：不是背驰（L61 第6段"背驰如果没有创新高，是不存在的"）',
             ('candidate', 2): '创新高，黄白线、面积都弱于 b：背驰段（"两个都满足就更标准了"）',
             ('candidate', 1): '面积超过 b，只剩黄白线弱：仍是背驰段（L27 第3段"只要其中一个符合"）',
             ('denied', 0): '黄白线也超过 b：不成立（L61 第5段"一旦力度大于前者……背驰段不成立"）'}
    for k, (key, a, z, c_) in enumerate(runs):         # 左上角从上往下列出，引线指到 c 上这一状态开始的点
        y_txt = 47.2 - k * 3.1
        x_txt = 2
        ax.annotate('#%d 起　%s' % (a, texts[key]), (a, full.ys[a]), xytext=(x_txt, y_txt), textcoords='data',
                    fontsize=8.4, color=DVC2 if key == ('candidate', 1) else phase_col[key], ha='left', va='center',
                    zorder=8, fontweight='bold', bbox=dv_bg(0.92),
                    arrowprops=dict(arrowstyle='-', color=phase_col[key], lw=0.9, alpha=0.8,
                                    connectionstyle='arc3,rad=0.0', shrinkA=0, shrinkB=3))
        ax.plot([a], [full.ys[a]], marker='o', markersize=5.5, color=phase_col[key], zorder=9)
    dv_verdict(ax, cp, extra='同一条记录，状态随 c 走出来而变（states_at）；\nc 只会越走越强，不成立之后不会再成立')
    dv_macd(ax2, full, (-1.25, 4.6), xl)
    for key, a, z, c_ in runs:
        ax2.axvline(a, color=phase_col[key], lw=1.0, ls=(0, (3, 2)), zorder=3)
    dv_forces(ax2, cp, 4.25, 3.95, xc=212, long=True)


def first_record(sc, k):
    return [r for r in sc.tr.records if r.pivot.index == k][0]


def step07_outcomes():
    """这次离开之后：回到中枢、扩张（只碰到 GG / 回到区间 / 穿过）、延伸——结局由 DivergenceTracker 给出。"""
    fig = plt.figure(figsize=(16, 10.2), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.16, wspace=0.06, left=0.02, right=0.99, top=0.9, bottom=0.03)
    cases = [
        ((0, 0), DV_NOTHIRD + [(195, 27), (210, 28.6)],
         '回到中枢（L24 第13段）', '离开 c 只有一段，回调 33→27 回到 B 的 [26, 29]：\nB 继续延伸，这次离开结束。"一旦出现背驰，\n'
         '其回跌，一定至少重新回到B段的中枢里"'),
        ((0, 1), DV_TREND + [(205, 29.5), (220, 33), (235, 30.8)],
         '扩张 · 只碰到 GG（L29 第5段）', 'c 含三买，B 已经结束；其后的中枢 C 最低 29.5：\n碰到 B 的 GG 30、没回到 [26, 29]——"背弛后最弱的\n'
         '反弹"（向下的对称：只触及 DD），最后一个中枢的级别扩展'),
        ((0, 2), DV_TREND + [(205, 27.5), (220, 32), (235, 29.5)],
         '扩张 · 回到区间（L24 第13段、L29 第2段）', '其后的中枢 C 回到了 B 的 [26, 29]（最低 27.5）：\n'
         '趋势背驰之后"一定至少回跌到B段中"做到了；\nB 与 C 重叠——级别扩展（背驰-转折定理的第一种结果）'),
        ((1, 0), DV_TREND + [(210, 24), (225, 29.5), (240, 26)],
         '扩张 · 穿过（L29 第9段）', '其后的中枢 C 跌穿 B 的 ZD 26（最低 24）："至少要\n重新触及最后一个中枢……将发生转折"，\n'
         '之后是更大级别的盘整或反向的趋势'),
        ((1, 1), DV_TREND + [(203, 32.5), (225, 40), (237, 37)],
         '延伸：背驰段最终没成为背驰（L43 第6段）', 'c 之后回头最低只到 32.5，没碰到 B 的 GG 30，其后的中枢 C\n在 B 之上：'
         '"小级别的延伸足以使得大级别最终摆脱背驰"——离开时\n是背驰段，结局是延伸'),
        ((1, 2), DV_BASE + DV_B + [(155, 40), (165, 35), (180, 43), (190, 38.5), (204, 42)],
         '不成立之后延伸（L61 第5段）', 'c = 26→40 一出来力度就大于 b：不成立；其后的中枢 C\n在 B 之上，上涨延续。26 只股票的 5 分钟图上，'
         '不成立\n之后延伸的约占 27%，背驰段之后只有 6%（docs 第6节）'),
    ]
    for (i, j), pts_, title, text in cases:
        sc = DvScene(pts_)
        r = first_record(sc, 1)
        ax = fig.add_subplot(gs[i, j])
        dv_price(ax, sc, title, (6.5, 46.5), (-8, 252), piv_names='ABC', gg=True)
        cp = r.last
        dv_leg(ax, r.c, DVC, 'c', dx=-7, dy=2.2, lw=8)
        B = sc.pivots[1]
        a = sc.X[B.first]
        for y, nm in ((B.gg, 'GG'), (B.zg, 'ZG'), (B.zd, 'ZD')):
            ax.text(a - 1.5, y, '%s %g' % (nm, y), fontsize=7.4, color=PIV, ha='right', va='center', bbox=dv_bg(),
                    zorder=6)
        oc = r.outcome.value if r.outcome is not None else ''
        word = r.outcome.label if r.outcome is not None else '还没有'
        if r.depth and oc == 'expanded':
            word += ' · ' + {'gg': '只碰到 GG', 'zone': '回到区间', 'through': '穿过'}[r.depth]
        col = {'returned': PIV, 'expanded': DVC, 'extended': C['down']}.get(oc, C['ink2'])
        head = 'c 结束时：%s · %s%s' % (cp.kind.label, ST_TEXT[cp.state.value], grade_text(cp)) if cp is not None else ''
        ax.text(0.02, 0.97, '%s\n结局：%s%s' % (head, word, '' if r.final else '（还会变）'), transform=ax.transAxes,
                fontsize=9, color=C['ink'], fontweight='bold', va='top', ha='left', linespacing=1.5,
                bbox=dict(facecolor=C['surface'], edgecolor=col, lw=1.4, boxstyle='round,pad=0.4'), zorder=9)
        note(ax, text, xy=(0.985, 0.03), ha='right', va='bottom', fs=8.1)
    fig.suptitle('这次离开之后：结局（DivergenceTracker 在其后的中枢出现、或价格回到 B 时给出）　蓝框 = 中枢 [ZD, ZG]，'
                 '细虚线 = GG / DD，淡橙 = 离开 c；C = 其后的中枢', x=0.01, y=0.985, ha='left', fontsize=12.5,
                 color=C['ink'], fontweight='bold')
    fig.text(0.01, 0.948, '"还会变"：其后的中枢 C 还没结束（没出现确认了的第三类买卖点），C 继续延伸时回头最远到哪里还可能变——'
                          '回放页面里能看到结局被改写的那一步（26 只股票的统计用数据最后一根K线时的结局，只有最后几次离开的还可能变）', fontsize=9.2, color=C['ink2'])
    return save(fig, 'step07_outcomes.png')


DV_NEST = [(0, 10), (30, 20), (45, 15), (60, 19), (75, 16), (95, 32), (110, 26), (125, 30), (140, 27), (164, 36),
           (176, 33), (200, 37.5)]
DV_NEST_LAST = [(185, 36.8), (190, 35.6), (200, 37.5)]     # c 最后一段里的三笔：33→36.8→35.6→37.5
L61_NAMES = {4: '65', 5: '66', 6: '67', 7: '68', 8: '69', 9: '70', 10: '71', 11: '72'}


def step07_nesting():
    """区间套：c 里面的线段层、笔层（L61 第7段：第二、三、四重背驰段；第一重在高一级，要多级别）。"""
    strokes, at = split3(DV_NEST, DV_NEST_LAST)
    sc = DvScene(DV_NEST, strokes=strokes, at=at)
    r = sc.record()
    cp = r.last
    layers = [cp] + list(r.nested)
    fig = plt.figure(figsize=(16, 10.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 1, height_ratios=[1.55, 1], hspace=0.04, left=0.02, right=0.99, top=0.9, bottom=0.03)
    ax = fig.add_subplot(gs[0])
    xl = (-6, 214)
    dv_price(ax, sc, '', (6.5, 41.5), xl, label_dx=7)
    for s in sc.S:
        ax.plot([s.start.raw_index, s.end.raw_index], [s.start.price, s.end.price], color=DVB, lw=1.0, alpha=0.6,
                zorder=3.5)
    for i, nm in L61_NAMES.items():
        x, y = DV_NEST[i]
        top = i + 1 < len(DV_NEST) and DV_NEST[i + 1][1] < y or i + 1 == len(DV_NEST)
        ax.text(x, y + (0.75 if top else -0.75), nm, fontsize=10, color=C['ink'], ha='center',
                va='bottom' if top else 'top', fontweight='bold', zorder=8, bbox=dv_bg(0.7))
    style = {0: (10, 0.26), 1: (6, 0.5), 2: (3.2, 0.9)}
    pos = {0: ((-9, 1.0), (-2, -2.2)), 1: ((-6, 1.6), (4, -1.5)), 2: ((-2.5, 1.2), (3.5, -1.0))}
    for x in layers:
        lw, al = style[x.layer]
        (bx, by), (cx, cy) = pos[x.layer]
        lb, lc = LEG_NAME[x.layer]
        dv_leg(ax, x.b, DVB, lb, dx=bx, dy=by, lw=lw, alpha=al, fs=12 if x.layer == 0 else 13)
        dv_leg(ax, x.c, DVC, lc, dx=cx, dy=cy, lw=lw, alpha=al, fs=12 if x.layer == 0 else 13)
    rows = []
    word = {0: '中枢层（第二重）', 1: '线段层（第三重）', 2: '笔层（第四重）'}
    for x in layers:
        rows.append('%s：%s %g→%g 对 %g→%g　%s · %s%s' % (
            word[x.layer], x.c.unit, x.c.start.price, x.c.end.price, x.b.start.price, x.b.end.price, x.kind.label,
            ST_TEXT[x.state.value], grade_text(x)))
    ax.text(0.01, 0.97, '\n'.join(rows), transform=ax.transAxes, fontsize=9.4, color=C['ink'], va='top', ha='left',
            linespacing=1.65, zorder=9, bbox=dict(facecolor=C['surface'], edgecolor=DVC, lw=1.4,
                                                  boxstyle='round,pad=0.5'))
    note(ax, 'L61 第7段："65开始的走势是第一重背驰段，69开始的是第二重背驰段……71开始的是第三重背驰段……71的内部背驰\n'
             '也出现，也就是第四重的背驰段出现了"。这里按原文给 65–72 编号：B = 66-69，b = 65-66，c = 69 起；c 的最后一段 71-72\n'
             '对 69-70 是第三重，71-72 里最后一笔对前一笔是第四重（L69 第7段"按照线段里笔的类背驰"）。第一重（65 起对 55-60，\n'
             '围绕高一级的中枢 60-65）要高一级的中枢，留到多级别（Step 9）。紫色细线 = 笔；里面两层是类背驰（L64 第7段）。',
         xy=(0.995, 0.03), ha='right', va='bottom', fs=8.5)
    ax2 = fig.add_subplot(gs[1])
    lo, hi = -1.25, 4.2
    dv_macd(ax2, sc, (lo, hi), xl)
    for leg, col in ((cp.b, DVB), (cp.c, DVC)):
        ax2.axvspan(leg.start.raw_index, leg.end.raw_index, color=col, alpha=0.08, lw=0, zorder=1)
    band = {1: 3.75, 2: 3.35}                         # 里面两层的范围画成横条
    for x in layers:
        ax2.plot([x.fb.dif_at, x.fc.dif_at], [x.fb.dif, x.fc.dif], color=DVC, lw=1.5 - 0.3 * x.layer,
                 ls=(0, (4, 2)), marker='o', markersize=4.5 - x.layer, zorder=6)
        if x.layer in band:
            y = band[x.layer]
            lb, lc = LEG_NAME[x.layer]
            for leg, col, nm in ((x.b, DVB, lb), (x.c, DVC, lc)):
                ax2.plot([leg.start.raw_index, leg.end.raw_index], [y, y], color=col, lw=5, alpha=0.7,
                         solid_capstyle='butt', zorder=5)
                ax2.text(leg.start.raw_index - 1, y, nm, color=col, fontsize=10, ha='right', va='center', zorder=6)
    txt = ['各层 b → c 的力度（✓ = c 弱于 b）']
    for x in layers:
        ok = ['✓' if k else '×' for k in x.weaker]
        txt.append('%s：黄白线 %s → %s %s · 面积 %s → %s %s' % (
            LAYER_WORD[x.layer], m3(x.fb.dif), m3(x.fc.dif), ok[0], m3(x.fb.area), m3(x.fc.area), ok[1]))
    note(ax2, '\n'.join(txt), xy=(0.01, 0.97), fs=8.8)
    note(ax2, '中枢层、线段层用同一个 MACD；笔层用K线图本身的 MACD（实际数据里中枢层、线段层默认看大一级周期，L50 第2段）。\n'
              '这个构造的例子只有一个周期，三层都是这一个', xy=(0.995, 0.03), ha='right', va='bottom', fs=8.3)
    fig.suptitle('区间套：背驰段里面的背驰段（L61 第7段、L27 第5段）　中枢层 c 对 b → c 的最后一段线段对前一段 → 再里面最后一笔对前一笔',
                 x=0.01, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold')
    return save(fig, 'step07_nesting.png')



# ============================================================================ Step 8：买卖点
class LiveScene(DvScene):
    """当下的走法：前 k 段整段喂入（同 DvScene），从第 k 段起每一段都逐根K线长出来——进行中那一段的终点跟着新的极值走，
    没变的端点、线段沿用同一个对象（与 SegmentBuilder 一样）。用来看候选的点怎样移动、失效。"""

    def __init__(self, points, k):
        from chanlun_oop.core.bsp import BSPTracker
        from chanlun_oop.core.divergence import DivergenceTracker
        from chanlun_oop.core.pivot import PivotDetector
        from chanlun_oop.core.trend import TrendTypeBuilder
        self.points, self.X = points, [x for x, _ in points]
        self.ys = l25_path(points)
        self.m = macd_of([RawBar(i, i, y, y + 0.04, y - 0.04, y) for i, y in enumerate(self.ys)])
        self.S = []
        self.det, self.tb = PivotDetector(), TrendTypeBuilder()
        self.tr = DivergenceTracker(macd=self.m, inner_macd=self.m)
        self.bt = BSPTracker()
        self.evs, self.bevs, self.steps = [], [], []
        P = xpts(points)
        M = []

        def step(at):
            self.det.update(M, at)
            self.tb.update(M, self.det.pivots, at)
            ev = self.tr.update(M, [], self.det.pivots, self.tb.trend_types, at).event
            self.evs.append(ev)
            self.bevs.append(self.bt.update(M, self.det.pivots, self.tr, ev, at).event)
            self.steps.append(at)

        for i in range(len(P) - 1):
            if M:
                g = M[-1]
                M[-1] = XSg(g.index, g.start, M[-1].end, 'confirmed')
            if i < k:
                M.append(XSg(i, P[i], P[i + 1], 'open'))
                step(self.X[i + 1])
                continue
            up = P[i + 1].price > P[i].price
            best = None
            for t in range(self.X[i] + 1, self.X[i + 1] + 1):
                y = self.ys[t]
                if best is None or (y - best) * (1 if up else -1) > 0:
                    best = y
                    end = XPt(i + 1, t, y, up)
                    if len(M) > i:
                        M[i] = XSg(i, P[i], end, 'open')
                    else:
                        M.append(XSg(i, P[i], end, 'open'))
                    step(t)
        self.M = M


BUY_C, SELL_C = C['up'], C['down']


def bs_mark(ax, p, off, fs=9.0, text=None, dx=0.0, dy=0.0, ha='center', size=10, label=True, color=None):
    """买卖点：买点 ▲ 画在点位下方、卖点 ▼ 画在上方；三类买卖点实心，盘整背驰点空心；失效、撤销的用灰色。"""
    buy = p.side > 0
    col = color or (C['muted'] if not p.is_live else (BUY_C if buy else SELL_C))
    y = p.price - off if buy else p.price + off
    hollow = p.kind.cls == 0 or not p.is_live
    ax.plot([p.point_at], [y], marker='^' if buy else 'v', markersize=size, markerfacecolor=C['surface'] if hollow else col,
            markeredgecolor=col, markeredgewidth=1.6, zorder=9, ls='none')
    if label:
        t = text if text is not None else '%s %g%s' % (p.kind.short, p.price, '' if p.is_live else ' ×')
        ax.text(p.point_at + dx, y + (-off * 0.9 if buy else off * 0.9) + dy, t, color=col, fontsize=fs, ha=ha,
                va='top' if buy else 'bottom', fontweight='bold', zorder=9, bbox=dv_bg(0.85))
    return y


def bs_lag(ax, p, ys, col=None):
    """从点位到成立那根K线（那时的收盘价）：成立要等决定点位的那段线段结束。"""
    if p.ended_at is None:
        return
    col = col or (BUY_C if p.side > 0 else SELL_C)
    e = min(p.ended_at, len(ys) - 1)
    ax.plot([p.point_at, e], [p.price, ys[e]], color=col, lw=1.0, ls=(0, (1.5, 1.8)), zorder=7)
    ax.plot([e], [ys[e]], marker='o', markersize=5.2, markerfacecolor=C['surface'], markeredgecolor=col,
            markeredgewidth=1.3, zorder=8, ls='none')


def bs_points(sc, kind=None):
    from chanlun_oop.core.bsp import BSKind
    return [p for p in sc.bt.points if kind is None or p.kind is BSKind(kind)]


DV_DOWN = [(0, 35), (30, 25), (45, 30), (60, 26), (75, 29), (95, 15), (110, 20), (125, 16), (140, 19), (160, 11),
           (170, 14), (190, 10)]                                      # DV_TREND 的镜像：下跌 a+A+b+B+c，一买 10
BS_CYCLE = DV_DOWN + [(205, 17), (215, 13), (235, 22), (245, 18), (265, 28), (275, 24), (285, 27), (293, 25), (310, 33),
                      (320, 29), (340, 35), (352, 30), (362, 33), (380, 24), (392, 28), (410, 21)]
BS_SMALL = [(0, 35), (30, 25), (45, 30), (60, 26), (75, 29), (90, 21), (102, 24), (112, 21.5), (122, 23.5), (137, 17),
            (147, 20), (165, 8), (180, 15), (190, 11), (205, 18), (215, 15)]


def step08_classes():
    """一段完整的下跌—上涨—下跌：每个买卖点都由 BSPTracker 在构造的走势上给出（MACD 真算）。"""
    sc = DvScene(BS_CYCLE)
    fig = plt.figure(figsize=(16, 10.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 1, height_ratios=[1.75, 1], hspace=0.04, left=0.02, right=0.99, top=0.885, bottom=0.03)
    ax, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    xl, yl = (-8, 430), (4.5, 48.5)
    dv_price(ax, sc, '', yl, xl, piv_names='ABCDE', label_dx=1.5)
    P = {(p.kind.value, p.price): p for p in sc.bt.points}
    b1, s1 = P[('B1', 10.0)], P[('S1', 35.0)]
    for p, (bx, by), (cx, cy, cf) in ((b1, (-9, 1.2), (7, 1.6, 0.25)), (s1, (-9, -1.6), (8, -1.8, 0.75))):
        cp = p.record.last
        dv_leg(ax, cp.b, DVB, 'b', dx=bx, dy=by, lw=8, alpha=0.22, fs=11)
        dv_leg(ax, cp.c, DVC, 'c', dx=cx, dy=cy, lw=8, alpha=0.22, fs=11, frac=cf)
    notes = {
        ('S3', 20.0): ('三卖 20（A 的，第一个中枢）', 0, 0),
        ('S3', 14.0): ('三卖 14（B 的，第二个中枢）', 14, 0),
        ('PB', 11.0): ('盘买 11 ×', -14, 0),
        ('B1', 10.0): ('一买 10', 0, 0),
        ('B2', 13.0): ('二买 13', 3, 0),
        ('B3', 18.0): ('三买 18（C 的，第一个中枢）', 6, 0),
        ('PS', 33.0): ('盘卖 33 ×', -12, 0),
        ('B3', 29.0): ('三买 29（D 的，第二个中枢）', 4, 0),
        ('S1', 35.0): ('一卖 35', 0, 0),
        ('S2', 33.0): ('二卖 33', 6, 0),
        ('S3', 28.0): ('三卖 28（E 的）', 4, 0),
    }
    for p in sc.bt.points:
        t = notes.get((p.kind.value, p.price))
        if t is None:
            continue
        bs_lag(ax, p, sc.ys, C['muted'] if not p.is_live else None)
        bs_mark(ax, p, 0.9, fs=9, text=t[0], dx=t[1], dy=t[2])
    expl = [
        '① 三卖 20、14：下跌里 A、B 各自向下离开后第一次回抽不回中枢（L20 第9段）；B 是第二个中枢，"第一个中枢的第三类买卖点，'
        '本质上就是最后一个合适的操作的机会"（L86 第18段）',
        '② 盘买 11：B 的离开刚出来时只能按盘整背驰比较；回抽 14 不回 B、再创新低——"盘整背驰转化为第三类卖点"，失效（L27 答疑11）',
        '③ 一买 10：c = 19→11→14→10 包含 B 的三卖、创新低、力度弱于 b——趋势背驰，"第一类买点肯定是趋势背驰构成的"（L27 第8段）',
        '④ 二买 13：一买之后第一段次级别上去（10→17）、再次回试的终点（L17 第13段、L101 第5段）；在 B 之下（L21 第6段）',
        '⑤ 三买 18：C 向上离开后第一次回试不回 [ZD, ZG]，第一个中枢的三买（L79 第14段）；之后的中枢 D 整个在 C 上方：新生',
        '⑥ 三买 29：D 的三买——第二个中枢以后"形成大级别中枢的概率将急促加大"（L79 第14段）',
        '⑦ 一卖 35、二卖 33、三卖 28：上涨 C+D 的 c 背驰；其后第一次次级别反弹不创新高；E 的三卖（L21 第11段：向上、向下都从买卖点开始、以买卖点结束）',
    ]
    ax.text(0.005, 0.985, '\n'.join(expl), transform=ax.transAxes, fontsize=8.6, color=C['ink'], va='top', ha='left',
            linespacing=1.6, zorder=10, bbox=dict(facecolor=C['surface'], edgecolor=C['grid'], lw=1.0,
                                                  boxstyle='round,pad=0.5', alpha=0.95))
    lo, hi = min(sc.m.dif + sc.m.hist), max(sc.m.dif + sc.m.hist)
    dv_macd(ax2, sc, (lo - 0.25, hi + 0.9), xl)
    for p in (b1, s1):
        cp = p.record.last
        for leg, col in ((cp.b, DVB), (cp.c, DVC)):
            ax2.axvspan(leg.start.raw_index, leg.end.raw_index, color=col, alpha=0.09, lw=0, zorder=1)
        ax2.plot([cp.fb.dif_at, cp.fc.dif_at], [cp.fb.dif, cp.fc.dif], color=DVC, lw=1.3, ls=(0, (4, 2)), marker='o',
                 markersize=4.5, zorder=6)
    note(ax2, '淡紫 / 淡橙 = 一买、一卖所比较的 b / c；橙色虚线连起两段黄白线的极值（c 弱于 b）', xy=(0.005, 0.96), fs=8.6)
    fig.suptitle('三类买卖点：一段完整的下跌—上涨—下跌（L21 第10–11段 买卖点的完备性定理、升跌完备性定理）　判断都由 BSPTracker 给出',
                 x=0.01, y=0.985, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold')
    fig.text(0.01, 0.938, '实心 ▲▼ = 三类买卖点（红买绿卖），空心 = 盘整背驰点（不是三类买卖点之一），灰 + × = 失效；点线连到成立的那根K线（那时的收盘价）'
                          '——成立要等决定点位的那段线段结束，这一段时间就是"确认时刻"的代价。\n'
                          '构造的走势：端点之间余弦插值成逐根收盘价，MACD(12,26,9) 真算；线段逐段喂给 PivotDetector、TrendTypeBuilder、'
                          'DivergenceTracker、BSPTracker（整段喂入：前一段在下一段走完时确认）', fontsize=9.1, color=C['ink2'],
             va='center', linespacing=1.6)
    return save(fig, 'step08_classes.png')


def b2_panel(fig, cell, points, title, text, pick='B2', macd=False, xl=(-6, 262), yl=(4.5, 43.5), h1=True,
             txt_xy=(0.985, 0.835)):
    sc = DvScene(points)
    if macd:
        ax, ax2 = dv_cell(fig, cell, ratio=(2.1, 1))
    else:
        ax, ax2 = fig.add_subplot(cell), None
    dv_price(ax, sc, title, yl, xl, piv_names='ABCD', gg=False)
    B = sc.pivots[1]
    a = sc.X[B.first]
    for y, nm in ((B.zg, 'ZG'), (B.zd, 'ZD')):
        ax.text(a - 1.5, y, '%s %g' % (nm, y), fontsize=7.4, color=PIV, ha='right', va='center', bbox=dv_bg(), zorder=6)
    shown = []
    for p in sc.bt.points:
        if p.point_at < 150 or p.kind.cls not in (1, 2, 3) or p.side < 0:
            continue
        bs_mark(ax, p, 0.9, fs=8.6, dx=6 if p.kind.cls == 3 and any(q.point_at == p.point_at for q in shown) else 0,
                dy=-1.6 if p.kind.cls == 3 and any(q.point_at == p.point_at for q in shown) else 0)
        bs_lag(ax, p, sc.ys)
        shown.append(p)
    q = next((p for p in sc.bt.points if p.kind.value == pick), None)
    if q is not None and h1 and q.info.get('h1') is not None:
        x0 = q.info['rebound']
        xa, xb = sc.X[x0], sc.X[min(x0 + 3, len(sc.X) - 1)]
        ax.plot([xa, xb + 4], [q.info['h1'], q.info['h1']], color=C['ink2'], lw=0.9, ls=(0, (4, 3)), zorder=3)
        ax.text(xb + 5, q.info['h1'] + 0.35, 'H1 %g' % q.info['h1'], fontsize=7.8, color=C['ink2'], va='bottom',
                ha='left', bbox=dv_bg(), zorder=7)
    if q is not None:
        word = {'beyond': '越过 H1：拿着，等第三类买点', 'within': '没越过 H1：坚决卖掉'}.get(q.outcome, '')
        head = '%s · %s%s' % (q.kind.label, {'b1': '依据：一买', 'small': '依据：小转大'}.get(q.info.get('basis'), ''),
                              ' · ' + {'third': '中枢之上（二三合一）', 'inside': '中枢之中', 'outside': '中枢之下',
                                       'past': '跌破一买'}.get(q.info.get('position'), ''))
        ax.text(0.02, 0.97, head + ('\n其后（L86 第21段）：' + word if word else ''), transform=ax.transAxes, fontsize=8.8,
                color=C['ink'], fontweight='bold', va='top', ha='left', linespacing=1.5, zorder=9,
                bbox=dict(facecolor=C['surface'], edgecolor=BUY_C, lw=1.3, boxstyle='round,pad=0.4'))
    note(ax, text, xy=txt_xy, ha='right', va='top', fs=8.0)
    if ax2 is not None:
        lo, hi = min(sc.m.dif + sc.m.hist), max(sc.m.dif + sc.m.hist)
        dv_macd(ax2, sc, (lo - 0.2, hi + 2.6), xl)
        cm = q.info.get('cmp') if q is not None else None
        if cm:
            M = sc.M
            for k, col in ((cm['b'][0], DVB), (cm['c'][0], DVC)):
                ax2.axvspan(M[k].start.raw_index, M[k].end.raw_index, color=col, alpha=0.14, lw=0, zorder=1)
            f = cm['force'].split('，')
            note(ax2, '淡橙 回试 17→9.4 对 淡紫 c 的最后一段 14→10：\n%s（%s）' % (
                f[0], '黄白线更弱，盘整背驰' if cm['weaker'][0] else '面积更小，盘整背驰'), xy=(0.01, 0.97), va='top', fs=7.7)
    return sc


def step08_second():
    """第二类买卖点：依据、位置、跌破一买、小转大、其后越不越过 H1。"""
    fig = plt.figure(figsize=(16, 11.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.14, wspace=0.05, left=0.02, right=0.99, top=0.9, bottom=0.03)
    b2_panel(fig, gs[0, 0], DV_DOWN + [(205, 17), (215, 13), (235, 22), (245, 18)],
             '一买之后第一次次级别回试（L17 第13段、L101 第5段）',
             '一买 10 之后第一段线段上去 10→17（H1），回试 17→13：\n二买 13，在 B 之下——"其后的力度就值得怀疑了，\n'
             '出现扩张性中枢的可能性极大"（L21 第6段）')
    b2_panel(fig, gs[0, 1], DV_DOWN + [(210, 23), (222, 20), (240, 26), (250, 23)],
             '二、三类买点合一（L21 第7段、L101 第8段）',
             '一买之后一段线段"凌厉地直接上破"B（10→23），回抽 20 不触及\nB 的 ZG 19：二三合一，"最强的情况……一般都对应V型反转"；\n'
             '按 L61 第9段组合的中枢 [11, 14] 在 20 也有三买')
    b2_panel(fig, gs[0, 2], DV_DOWN + [(210, 21), (222, 17.5), (240, 24), (250, 21)],
             '中枢之中（L21 第6段）',
             '回试 17.5 在 B 的 [16, 19] 里："出现中枢扩张与新生的机会对半"；\n回试只要在 B 的 ZD 之上，就在组合出的中枢 [11, 14] 之上——\n'
             '这里同时是它的三买（L101 第13段：都是中枢震荡的结果）')
    b2_panel(fig, gs[1, 0], DV_DOWN + [(205, 17), (216, 9.4), (230, 15), (240, 12)],
             '跌破一买：要构成盘整背驰（L101 第10段）',
             '回试 17→9.4 跌破一买 10（中枢 C 已形成，这次离开已结束），对 c 的\n最后一段构成盘整背驰：二买 9.4——"最弱的情况"；力度不弱就不是',
             macd=True, h1=False, yl=(4.5, 47.5))
    b2_panel(fig, gs[1, 1], BS_SMALL, '小级别转大级别：没有一买时的二买（L53 第7段）',
             'c = 23.5→17→20→8 含 B 的三卖，但力度大于 b：背驰段不成立，\n本级别没有一买；8 之后一段上去、一段回试不创新低：二买 11——\n'
             '"在小级别转大级别的情况下，第二类买卖点就是最佳的"', xl=(-6, 228))
    b2_panel(fig, gs[1, 2], DV_DOWN + [(205, 17), (215, 13), (230, 16.5), (240, 12.5)],
             '其后没越过 H1：卖掉（L86 第21段）',
             '"稳妥的第二类买点法"：二买 13 之后下一段次级别上去只到 16.5，\n没越过第一段上去的高点 H1 = 17——"坚决卖掉"；越过了就拿着，\n'
             '"等待是否出现第三类买点"（第一张小图）')
    fig.suptitle('第二类买卖点：第一类买点之后第一次次级别回试的结束点（L17 第13段、L101 第5段）——依据、位置、跌破一买、小转大、'
                 '其后的走法', x=0.01, y=0.985, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold')
    fig.text(0.01, 0.948, '蓝框 = 中枢 [ZD, ZG]（B = 下跌的最后一个中枢）；实心 ▲▼ = 三类买卖点，点线连到成立的那根K线；虚线 H1 = 一买之后'
                          '第一段次级别上去的高点。左下的 MACD 小图：淡紫 = c 的最后一段，淡橙 = 回试那一段', fontsize=9.2,
             color=C['ink2'])
    return save(fig, 'step08_second.png')


def b3_panel(ax, sc, title, text, piv=0, xl=(-6, 236), yl=(6.5, 47.5), gg=True):
    dv_price(ax, sc, title, yl, xl, piv_names='ABC', gg=gg)
    P = sc.pivots[piv]
    a = sc.X[P.first]
    for y, nm in ((P.gg, 'GG'), (P.zg, 'ZG'), (P.zd, 'ZD')):
        ax.text(a - 1.5, y, '%s %g' % (nm, y), fontsize=7.4, color=PIV, ha='right', va='center', bbox=dv_bg(), zorder=6)
    for p in sc.bt.points:
        if p.kind.cls != 3 or p.side < 0:
            continue
        bs_mark(ax, p, 1.0, fs=8.8, text='%s %g%s' % (p.kind.short, p.price, '' if p.is_live else ' ×'))
        bs_lag(ax, p, sc.ys)
    note(ax, text, xy=(0.985, 0.03), ha='right', va='bottom', fs=8.1)


def step08_third():
    """第三类买卖点：新生与扩张（GG 之外 / 进了震荡区间）、第几个中枢、当下的候选与失效。"""
    fig = plt.figure(figsize=(16, 10.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 2, hspace=0.13, wspace=0.05, left=0.02, right=0.99, top=0.9, bottom=0.03)
    base = DV_BASE + [(95, 30)]
    cases = [
        ((0, 0), base + [(110, 25), (125, 35), (140, 28), (155, 33), (170, 29), (190, 40)],
         '回试在 GG 之外：其后的中枢新生（L21 第4段）',
         'A 向上离开后第一次回试 25 > ZG 19（L20 第9段），也在 GG 20 之上；\n其后的中枢 B 整个在 A 的震荡区间之上（后 DD 25 > 前 GG 20，L20 中心定理二）：\n'
         '新生——"中枢新生，就形成一个上涨的趋势"'),
        ((0, 1), base + [(110, 19.5), (125, 35), (140, 28), (155, 33), (170, 29), (190, 40)],
         '回试进了震荡区间：三买照样成立，其后多半扩张（L30 答疑7）',
         '回试 19.5 > ZG 19，但跌进了 [DD, GG]——"关键是中枢，而不是围绕中枢的瞬间波动"，\n三买成立；其后的中枢从回试那一段开始，它的 DD 就是 19.5，'
         '\n与 A 的震荡区间重叠：扩张（"中枢扩张导致一个更大级别的中枢"）'),
        ((1, 0), base + [(110, 25), (125, 35), (140, 28), (155, 33), (170, 29.5), (190, 41), (200, 36), (215, 45), (225, 41)],
         '第二个中枢的三买（L79 第14段、L86 第18段）',
         'A 的三买 25 是第一个中枢的；B 与 A 是上涨关系，B 的三买 36 是同向的第 2 个中枢的——\n"第二个中枢以后，形成大级别中枢的概率将急促加大"，"尽量只介入第一个中枢的'
         '\n第三类买点"'),
    ]
    for (i, j), pts_, title, text in cases:
        sc = DvScene(pts_)
        ax = fig.add_subplot(gs[i, j])
        b3_panel(ax, sc, title, text)
        for p in sc.bt.points:
            if p.kind.cls == 3 and p.side > 0:
                word = {'new': ' · 其后新生', 'expand': ' · 其后扩张', 'reverse': ' · 其后反向'}.get(p.outcome, '')
                ax.text(p.point_at + 3, p.price - 4.4, '第 %d 个中枢%s' % (p.info['order'], word), fontsize=8.2,
                        color=BUY_C, ha='left', va='top', zorder=9, bbox=dv_bg(0.85))
    # 当下：回试还在走是候选，碰到 ZG 就失效
    pts_ = base + [(130, 17.5), (150, 27)]
    sc = LiveScene(pts_, 5)
    ax = fig.add_subplot(gs[1, 1])
    dv_price(ax, sc, '当下：回试还在走只是候选，碰到中枢就失效（L20 第9段）', (6.5, 36.8), (-6, 168), piv_names='A',
             gg=False)
    A = sc.pivots[0]
    for y, nm in ((A.zg, 'ZG'), (A.zd, 'ZD')):
        ax.text(sc.X[A.first] - 1.5, y, '%s %g' % (nm, y), fontsize=7.4, color=PIV, ha='right', va='center',
                bbox=dv_bg(), zorder=6)
    b3 = [p for p in sc.bt.points if p.kind.cls == 3 and p.side > 0][0]
    hist = [(at, pr) for at, st, k, pr in b3.history if st == 'candidate']
    xs = [at for at, pr in hist]
    ax.plot(xs, [pr - 0.7 for at, pr in hist], color=BUY_C, lw=1.2, ls='none', marker='^', markersize=5,
            markerfacecolor=C['surface'], zorder=8)
    ax.annotate('#%d 起：回试低点 %.4g > ZG：三买候选，低点跟着下移（moved = %d）' % (b3.first_at, hist[0][1], b3.moved),
                (xs[0], hist[0][1] - 0.8), xytext=(-2, 34.6), textcoords='data', fontsize=8.4, color=BUY_C,
                fontweight='bold', ha='left', va='center', bbox=dv_bg(0.9),
                arrowprops=dict(arrowstyle='-', color=BUY_C, lw=0.9))
    yfail = sc.ys[b3.closed_at]
    ax.plot([b3.closed_at], [yfail], marker='x', markersize=10, color=C['ink'], mew=2, zorder=9)
    ax.annotate('#%d：回试到 %.4g，碰到了 ZG %g——三买失效（returned），A 继续延伸' % (b3.closed_at, yfail, A.zg),
                (b3.closed_at, yfail), xytext=(-2, 32.2), textcoords='data', fontsize=8.4, color=C['ink'],
                fontweight='bold', ha='left', va='center', bbox=dv_bg(0.9),
                arrowprops=dict(arrowstyle='-|>', color=C['ink'], lw=0.9, connectionstyle='arc3,rad=-0.15'))
    note(ax, '这一段（30→17.5）是逐根K线长出来的：每根K线创新低，进行中的线段终点跟着走，Step 5、7、8 都重新算一遍。\n'
             '成立要等回试那一段结束（下一段出现）；还在走的时候，候选随时可能失效', xy=(0.985, 0.03), ha='right',
         va='bottom', fs=8.1)
    fig.suptitle('第三类买卖点：离开后第一次次级别回试不回中枢（L20 第9段）——其后新生还是扩张（L21 第4段）、第几个中枢（L79 第14段）、'
                 '当下的候选', x=0.01, y=0.985, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold')
    fig.text(0.01, 0.948, '蓝框 = 中枢 [ZD, ZG]，细虚线 = 震荡区间的 GG / DD；▲ = 第三类买点，点线连到成立的那根K线；'
                          '其后的中枢与它的关系用 L20 中心定理二（后 DD > 前 GG 为上涨，重叠为扩张）', fontsize=9.2, color=C['ink2'])
    return save(fig, 'step08_third.png')


# ============================================================================ Step 9：L91 相邻两级的组合
STAGE_FILL = {'calm': '#d9d8d2', 'warn': '#f6d28a', 'alert': '#f0a35a', 'sick': '#d9534f', 'hold': '#9db8de',
              'turning': '#6f8fc8'}


def step09_recursion():
    """Step 9：只在最低级别画线段，往上递归。左 = L54 第4–21段的例子（d1=g2、d2=g4）：线段 → 1 分钟中枢与走势类型 →
    5 分钟级别的次级别走势 → 5 分钟中枢 [d3, g5]（第二种分解）；右 = L33 第2段：9 段的中枢按 3+3+3 拆成三个本级别的走势，
    三者重叠就是上一级的中枢，区间 = 3+3+3 的区间。都由 TrendTypeBuilder、LevelMoveBuilder、PivotDetector 实际算出。"""
    from chanlun_oop.core.recursion import build_level_moves
    from chanlun_oop.core.trend import TrendTypeBuilder
    L1, L2 = C['ink'], C['accent']
    fig = plt.figure(figsize=(16, 7.6), facecolor=C['surface'])
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.12, left=0.04, right=0.985, top=0.8, bottom=0.07)
    fig.suptitle('Step 9：只在最低级别画线段，往上全靠中枢与走势类型的递归（L63 第5段、L35 第4段、2007-07-11 答疑7）\n'
                 '三个连续的下一级走势类型重叠 = 上一级中枢；9 段的中枢按 3+3+3 拆成三个本级别的走势（L33 第2段、2007-07-31 答疑7）',
                 x=0.01, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold', linespacing=1.5)

    def panel(ax, prices, names, title, mark_groups=None, first=None):
        M = moves(prices)
        P = find_pivots(M)
        T = TrendTypeBuilder().process(M, P)
        L = build_level_moves(M, T, '5分钟')
        P2 = find_pivots(L, None, 'move', '5分钟')
        lo, hi = min(prices), max(prices)
        ax.set_ylim(lo - (hi - lo) * 0.14, hi + (hi - lo) * 0.2)
        ax.set_xlim(-0.8, len(prices) - 0.2)
        ax.set_facecolor(C['surface'])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.tick_params(axis='y', labelsize=8.2, colors=C['ink2'])
        ax.grid(axis='y', color=C['grid'], lw=0.7)
        for p in P:                                            # 1 分钟中枢（线段构成）
            a, b = p.first, p.first + p.count
            ax.add_patch(Rectangle((a, p.zd), b - a, max(p.zg - p.zd, (hi - lo) * 0.006), facecolor=C['muted'],
                                   alpha=0.16, edgecolor=C['muted'], lw=1.0, zorder=1))
            ax.text(a, p.zg, ' 1分钟中枢 [%g, %g]%s' % (p.zd, p.zg, '，%d 段' % p.done if p.done >= 6 else ''),
                    fontsize=8, color=C['ink2'], va='bottom', zorder=6)
        for p in P2:                                           # 5 分钟中枢（三个 1 分钟走势重叠）
            ms = L[p.first:p.first + 3]
            a, b = ms[0].start_at, ms[-1].end_at
            ax.add_patch(Rectangle((a, p.zd), b - a, p.zg - p.zd, facecolor=L2, alpha=0.12, edgecolor=L2, lw=2.0,
                                   zorder=2))
            ax.text(b, p.zd, '5分钟中枢 [%g, %g] ' % (p.zd, p.zg), fontsize=9, color=L2, ha='right', va='top',
                    fontweight='bold', zorder=7)
        draw_moves(ax, M, names=names, fs=8.4)
        for m in L:                                            # 5 分钟级别的次级别走势
            ax.plot([m.start_at, m.end_at], [m.start.price, m.end.price], color=L2, lw=7, alpha=0.35,
                    solid_capstyle='round', zorder=3, ls='-' if m.status != 'open' else (0, (1.2, 1.6)))
        if mark_groups:
            for g, (a, b) in enumerate(mark_groups):
                lo_g, hi_g = min(prices[a:b + 1]), max(prices[a:b + 1])
                ax.add_patch(Rectangle((a - 0.08, lo_g - (hi - lo) * 0.02), b - a + 0.16, hi_g - lo_g + (hi - lo) * 0.04,
                                       fill=False, edgecolor=C['accent2'], lw=1.3, ls=(0, (4, 2)), zorder=4))
                ax.text((a + b) / 2, hi_g + (hi - lo) * 0.03, first[g] if first else '第 %d 组' % (g + 1), fontsize=8.4,
                        color=C['accent2'], ha='center', va='bottom', fontweight='bold')
        ax.set_title(title, loc='left', fontsize=10, color=C['ink'], linespacing=1.5)
        return M, P, L, P2

    names = 'g0 d1 g1 d2 g2 d3 g3 d4 g4 d5 g5 d6 g6 d7 g7 d8'.split()
    pr = (18.5, 17.0, 18.0, 16.0, 17.0, 15.0, 16.5, 14.0, 16.0, 14.5, 16.3, 14.2, 15.5, 13.0, 15.2, 12.0)
    ax = fig.add_subplot(gs[0, 0])
    M, P, L, P2 = panel(ax, pr, names, 'L54 第4–21段（d1=g2、d2=g4，每段看成线段）：到 d2 形成 1 分钟中枢 [d1, g1]，g3 第三类卖点；\n'
                        '第一种分解（橙框）：三个 1 分钟中枢重叠成 5 分钟中枢 [d2, g5]（第18–19段）；\n'
                        '递归（蓝）：1 分钟走势类型连成 5 分钟级别的走势，三段重叠 = [d3, g5]，即第二种分解（第20–21段）',
                        mark_groups=[(1, 4), (4, 7), (7, 10)], first=['(d1g1+g1d2+d2g2)', '(g2d3+d3g3+g3d4)', '(d4g4+g4d5+d5g5)'])
    note(ax, '递归：9 段的 1 分钟中枢（d3 起）3+3+3 → 三个 1 分钟走势；\n与前面那段 1 分钟盘整（g0→d3）三段重叠 → 5 分钟中枢\n'
         'd7g7 碰到 [d3, g5]：中枢震荡，不是第三类卖点（第21段）', xy=(0.99, 0.03), ha='right', va='bottom', fs=8.4)
    ax = fig.add_subplot(gs[0, 1])
    pr2 = (40, 20, 28, 21, 27, 22, 29, 23, 26, 24, 27)
    zone = find_pivots(moves(pr2))[0].upgrade_zone()
    panel(ax, pr2, None, 'L33 第2段："一旦出现6段的延伸，加上形成中枢本身的那三段，\n就构成更大级别的中枢了"——'
          '1 分钟中枢 9 段，每 3 段一组是一个 1 分钟的走势，\n三组重叠：5 分钟中枢 = 3+3+3 的区间 [%g, %g]' % zone,
          mark_groups=[(0, 3), (3, 6), (6, 9)])
    return save(fig, 'step09_rules.png')


def step09_pairs():
    """L91 第12–16段：大一级 × 小一级的 16 种组合（判断由 core.multilevel.diagnose 给出），以及大一级一笔转向前的经过。"""
    from chanlun_oop.core.multilevel import STAGE_LABEL, STAGE_QUOTE, diagnose
    from chanlun_oop.core.stroke_state import DOWN_BOTTOMING, DOWN_EXTENDING, UP_EXTENDING, UP_TOPPING
    states = [UP_EXTENDING, UP_TOPPING, DOWN_EXTENDING, DOWN_BOTTOMING]
    names = {UP_EXTENDING: '(1,1) 向上笔延伸', UP_TOPPING: '(1,0) 顶分型构造', DOWN_EXTENDING: '(-1,1) 向下笔延伸',
             DOWN_BOTTOMING: '(-1,0) 底分型构造'}
    fig = plt.figure(figsize=(15.5, 9.6), facecolor=C['surface'])
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.18)
    fig.suptitle('L91 笔状态矩阵：相邻两级的 16 种组合（大一级 × 小一级）与"病"的阶段（L91 第12–16段）\n'
                 '颜色 = 第14–15段的阶段（以大一级笔的方向为准）；数字 = 第16段的等级（原文说的是下跌，上涨由对称推出）',
                 x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    ax = fig.add_subplot(gs[0, 0])
    ax.set_xlim(-0.05, 4.05)
    ax.set_ylim(-0.05, 4.6)
    ax.axis('off')
    for i, h in enumerate(states):
        for j, l in enumerate(states):
            p = diagnose('大一级', '小一级', h, l)
            y = 3 - i
            ax.add_patch(Rectangle((j + 0.03, y + 0.03), 0.94, 0.94, facecolor=STAGE_FILL[p.stage], edgecolor='white',
                                   lw=2))
            short = {'calm': '两级同向延伸', 'warn': '小警告', 'alert': '重要警告', 'sick': '欲病向已病发展',
                     'hold': '大一级分型构造中\n小一级仍在延伸', 'turning': '两级都在\n分型构造中'}[p.stage]
            ax.text(j + 0.5, y + 0.64, short, ha='center', va='center', fontsize=9.6, color=C['ink'], fontweight='bold',
                    linespacing=1.25)
            sub = p.grade_label.replace('（有可能出现转机）', '\n有可能出现转机').replace('（有可能出现转折）', '\n有可能出现转折') \
                if p.grade is not None else STAGE_QUOTE[p.stage]
            ax.text(j + 0.5, y + 0.27, sub + ('（第16段）' if p.grade is not None and p.grade < 4 else ''), ha='center',
                    va='center', fontsize=8.4, color=C['ink2'], linespacing=1.2)
        ax.text(-0.04, 3 - i + 0.5, names[h], ha='right', va='center', fontsize=9.4, color=C['ink'])
    for j, l in enumerate(states):
        ax.text(j + 0.5, 4.12, names[l].replace(' ', '\n'), ha='center', va='center', fontsize=9.2, color=C['ink'])
    ax.text(2.0, 4.52, '小一级的状态', ha='center', fontsize=10, color=C['ink2'])
    ax.text(-0.95, 2.0, '大一级的状态', ha='center', va='center', rotation=90, fontsize=10, color=C['ink2'])
    # ---- 右：一笔转向前的经过
    ax = fig.add_subplot(gs[0, 1])
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    seq = [('calm', '大一级 (1,1)，小一级 (1,1)', '两级同向延伸：小一级的波动"没有太大的价值"（第12段）'),
           ('warn', '小一级出现 (1,0)', '小警告；"只出现在1个5分钟的K线里，那么不足以破坏5分钟的结构"（第14段）'),
           ('alert', '小一级的 (1,0) 确认、转为 (-1,1)', '重要警告，"向欲病发展"（第14段）'),
           ('sick', '小一级 (-1,1) 导致大一级 (1,0) 在形成', '"欲病向已病发展"（第15段）'),
           (None, '大一级的 (1,0) 确认、转为 (-1,1)', '"确认已病"（第15段）；L102 第11段：高级别的改变先从低级别开始')]
    ax.text(0.2, 9.75, '大一级一笔（以向上为例）转向前的经过', fontsize=11, color=C['ink'], fontweight='bold', va='top')
    for k, (st, head, tail) in enumerate(seq):
        y = 8.6 - k * 1.75
        col = STAGE_FILL[st] if st else C['down']
        ax.add_patch(Rectangle((0.2, y - 0.55), 0.55, 1.1, facecolor=col, edgecolor='none'))
        ax.text(1.0, y + 0.22, head, fontsize=10, color=C['ink'], fontweight='bold', va='center')
        ax.text(1.0, y - 0.32, tail, fontsize=8.8, color=C['ink2'], va='center')
        if k + 1 < len(seq):
            ax.add_patch(FancyArrowPatch((0.475, y - 0.6), (0.475, y - 1.15), arrowstyle='-|>', mutation_scale=12,
                                         color=C['muted'], lw=1.2))
    ax.text(0.2, 0.15, '数据（26 只股票，第 5 节）：大一级转向前最后的阶段，九成以上是"欲病向已病发展"。\n'
                       '"两级都在分型构造中"、"大一级分型构造中、小一级仍在原方向延伸"是第16段的第四、第三等级。',
            fontsize=8.8, color=C['ink2'], va='bottom')
    return save(fig, 'step09_pairs.png')


# ============================================================================ Step 10：回测
def _bt_path(ax, pts, color=None, lw=2.4, ls='-', alpha=1.0, z=4):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color or C['ink'], lw=lw, ls=ls, alpha=alpha, zorder=z, solid_capstyle='round',
            solid_joinstyle='round')


def _bt_mark(ax, x, y, buy, text, ha='center', fs=9, hollow=False, dy=0.0, col=None):
    cc = col or (C['up'] if buy else C['down'])
    yy = y - 0.32 if buy else y + 0.32
    ax.plot([x], [yy], marker='^' if buy else 'v', markersize=11, markerfacecolor=C['surface'] if hollow else cc,
            markeredgecolor=cc, markeredgewidth=1.8, zorder=8)
    if text:
        ax.text(x, yy + (-0.42 if buy else 0.42) + dy, text, color=cc, fontsize=fs, fontweight='bold', ha=ha,
                va='top' if buy else 'bottom', linespacing=1.35, zorder=8,
                bbox=dict(facecolor=C['surface'], edgecolor='none', pad=0.4, alpha=0.9))


def _bt_fill(ax, x, y, buy, text, ha='left', dx=1.0, fs=8.8):
    col = C['accent'] if buy else C['accent2']
    ax.plot([x], [y], marker='o', markersize=8.5, color=col, markeredgecolor=C['surface'], markeredgewidth=1.2, zorder=9)
    ax.text(x + (dx if ha == 'left' else -dx), y, text, color=col, fontsize=fs, fontweight='bold', ha=ha, va='center',
            zorder=9, linespacing=1.35, bbox=dict(facecolor=C['surface'], edgecolor='none', pad=0.4, alpha=0.9))


def step10_rules():
    """原文的操作程式怎样落到回测：入场（三买成立的时刻、B3N 在小一级介入）、出场 E1–E4、成交的时间顺序。"""
    fig = plt.figure(figsize=(16, 12.2), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 2, height_ratios=[1.45, 1], hspace=0.2, wspace=0.06, left=0.02, right=0.99, top=0.91,
                          bottom=0.03)
    pivot = [(0, 10.0), (8, 14.0), (16, 11.0), (24, 13.4), (32, 11.6)]
    zd, zg = 11.6, 13.4
    # ---- 左上：第一个中枢的三买 → 新的次级别向上不创新高（E1）
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, '① 三买入场，回试之后第一段向上没越过离开段的高点：E1 全部卖出（L79 第12段）', 8.6, 19.6, -3, 98)
    ax.add_patch(Rectangle((0, zd), 32, zg - zd, facecolor=C['accent'], alpha=0.12, edgecolor=C['accent'], lw=1.8))
    ax.text(10, zg + 0.12, '第一个中枢 [%g, %g]' % (zd, zg), color=C['accent'], fontsize=9, va='bottom')
    _bt_path(ax, pivot)
    _bt_path(ax, [(32, 11.6), (44, 17.0), (52, 14.3)])
    _bt_path(ax, [(52, 14.3), (64, 16.2)], ls=(0, (6, 3)))
    _bt_path(ax, [(64, 16.2), (71, 14.2)], ls=(0, (1.2, 2.6)), lw=2.2)
    ax.text(37.5, 15.4, '离开', fontsize=10, color=C['ink2'], ha='right', style='italic')
    ax.text(48.8, 16.3, '回试', fontsize=10, color=C['ink2'], ha='left', style='italic')
    ax.plot([44, 72], [17.0, 17.0], color=C['violet'], lw=1.2, ls=(0, (5, 3)))
    ax.text(45, 17.15, '离开段的高点 17', color=C['violet'], fontsize=9, va='bottom')
    ax.plot([32, 56], [zg, zg], color=C['up'], lw=1.0, ls=(0, (3, 2)))
    _bt_mark(ax, 52, 14.3, True, '三买 14.3 > ZG\n（点位）', ha='center')
    ax.plot([55.5], [14.85], marker='o', markersize=8.5, color=C['accent'], markeredgecolor=C['surface'],
            markeredgewidth=1.2, zorder=9)
    ax.annotate('回试那段次级别走势结束\n= 三买成立，下一根K线开盘买入', (55.7, 14.75), xytext=(58.5, 12.6), fontsize=8.8,
                color=C['accent'], fontweight='bold', va='top', linespacing=1.35,
                arrowprops=dict(arrowstyle='-|>', color=C['accent'], lw=1.0))
    _bt_fill(ax, 67.5, 15.2, False, 'E1：这段向上的高点 16.2\n没越过 17，全部卖出\n（新的次级别向上不能新高）', ha='left',
             dx=1.4)
    ax.text(0, 9.0, '入场比点位晚：三买要等回试那段次级别走势结束才成立（Step 8；1 分钟级别上是线段）。B3N 改在小一级的一买 / 盘买成立时介入\n'
                    '（L24 第10段"在次级别的第一类买点回补，刚好这反而构成该级别的第三类买点"）——早一些、便宜一些。',
            fontsize=8.8, color=C['ink2'], va='bottom', linespacing=1.5)
    # ---- 右上：越过 → 中枢上移；背驰卖一半（E2），再一个次级别不创新高 → 全部（E1）
    ax = fig.add_subplot(gs[0, 1])
    frame(ax, '② 越过就持有（中枢上移）；背驰先卖一半（E2，L79 第13段），再不创新高卖掉其余（E1）', 8.6, 23.4, -3, 124)
    ax.add_patch(Rectangle((0, zd), 32, zg - zd, facecolor=C['accent'], alpha=0.12, edgecolor=C['accent'], lw=1.8))
    _bt_path(ax, pivot)
    path = [(32, 11.6), (44, 17.0), (52, 14.3), (62, 19.0), (70, 16.6), (78, 18.6), (86, 17.0), (94, 21.4),
            (101, 19.4), (108, 20.8)]
    _bt_path(ax, path)
    _bt_path(ax, [(108, 20.8), (113, 19.6)], ls=(0, (1.2, 2.6)), lw=2.2)
    ax.add_patch(Rectangle((62, 17.0), 24, 1.6, facecolor=C['accent'], alpha=0.10, edgecolor=C['accent'], lw=1.4,
                           ls=(0, (5, 3))))
    ax.text(63, 18.75, '新的中枢（上移）', color=C['accent'], fontsize=8.8, va='bottom')
    _bt_mark(ax, 52, 14.3, True, '三买', ha='center')
    _bt_fill(ax, 54.5, 15.1, True, '买入', ha='left', dx=1.0)
    ax.plot([44, 66], [17.0, 17.0], color=C['violet'], lw=1.1, ls=(0, (5, 3)))
    ax.text(57, 19.6, '越过 17、力度不弱：\n继续持有（E1 通过）', fontsize=8.8, color=C['ink2'], ha='center', va='bottom')
    _bt_mark(ax, 94, 21.4, False, '一卖（上移出现背驰）', ha='right')
    _bt_fill(ax, 97.5, 20.4, False, 'E2 卖一半', ha='left', dx=1.0)
    ax.plot([94, 112], [21.4, 21.4], color=C['violet'], lw=1.1, ls=(0, (5, 3)))
    _bt_fill(ax, 110.5, 20.2, False, '', ha='left')
    ax.annotate('一个次级别下来、一个次级别上去，\n不创新高：E1 卖掉其余', (110.4, 20.0), xytext=(122, 17.6), fontsize=8.8,
                color=C['accent2'], fontweight='bold', ha='right', va='top', linespacing=1.35,
                arrowprops=dict(arrowstyle='-|>', color=C['accent2'], lw=1.0))
    ax.text(0, 9.0, 'E3：操作级别出现第二类、第三类卖点就全部卖出（L49 第9段、L80 第28段"第二次改正错误的机会"）。\n'
                    'E4：入场依据的买点失效、撤销，或一买 / 盘买 / 区间套的点位被跌破，就全部卖出（实现约定）。',
            fontsize=8.8, color=C['ink2'], va='bottom', linespacing=1.5)
    # ---- 左下：一买 / 盘买 / 区间套的 E1 从转折后第二段向上起
    ax = fig.add_subplot(gs[1, 0])
    frame(ax, '③ 一买、盘买、区间套：转折后第二段向上要越过第一段向上（L86 第21段）', 7.4, 17.6, -3, 84)
    down = [(0, 16.6), (10, 12.4), (18, 14.6), (30, 9.2)]
    _bt_path(ax, down)
    _bt_path(ax, [(30, 9.2), (42, 13.6), (50, 11.0), (62, 14.6), (70, 12.8)])
    _bt_mark(ax, 30, 9.2, True, '一买 / 盘买（背驰）\n或：小一级逐级都是背驰段\n（区间套，L27 第5段）', ha='center')
    _bt_fill(ax, 33.5, 10.6, True, '成立后买入', ha='left', dx=1.0)
    ax.plot([42, 66], [13.6, 13.6], color=C['violet'], lw=1.1, ls=(0, (5, 3)))
    ax.text(36, 14.25, '第一段向上：不比较', fontsize=8.8, color=C['ink2'], ha='center')
    ax.text(56, 15.2, '第二段向上越过第一段：持有\n（不越过、或盘整背驰：E1 卖出）', fontsize=8.8, color=C['ink2'], ha='center',
            va='bottom')
    ax.plot([30, 80], [9.2, 9.2], color=C['up'], lw=1.0, ls=(0, (3, 2)))
    ax.text(80, 9.0, '跌破点位：E4', fontsize=8.8, color=C['up'], ha='right', va='top')
    # ---- 右下：成交的时间顺序
    ax = fig.add_subplot(gs[1, 1])
    frame(ax, '④ 时间顺序：第 k 根收盘看到的结构下单，第 k+1 根开盘成交', 0.0, 10.0, 0, 100)
    bars = [(4, 6.2, 4.6), (9, 6.6, 5.4), (14, 6.0, 5.0), (19, 6.4, 5.2), (24, 7.0, 5.9), (29, 7.4, 6.6),
            (45, 7.6, 6.8), (50, 7.9, 7.1), (55, 8.3, 7.5), (60, 7.9, 7.2)]
    for x, h, l in bars:
        ax.plot([x, x], [l, h], color=C['raw_dark'], lw=4.5, solid_capstyle='butt', zorder=3)
    ax.axvline(37, color=C['axis'], lw=1.2, ls=(0, (4, 3)))
    ax.text(36, 9.3, '第 D 天', ha='right', fontsize=9.5, color=C['ink2'])
    ax.text(38, 9.3, '第 D+1 天', ha='left', fontsize=9.5, color=C['ink2'])
    ax.annotate('第 k 根收盘：分析器更新到这根，\n买点成立，程式下买单', (29, 7.5), xytext=(4, 8.6), fontsize=8.8,
                color=C['ink'], arrowprops=dict(arrowstyle='-|>', color=C['muted'], lw=1.0), va='center')
    _bt_fill(ax, 45, 6.95, True, '第 k+1 根开盘成交\n开盘价 + 1 个价位滑点，100 股一手', ha='left', dx=1.6)
    ax.text(64, 6.0, 'T+1：当天买的第二天才能卖；\n一字涨停买不进、一字跌停卖不出，单子留着；\n买单一天没成交就作废', fontsize=8.8,
            color=C['ink2'], va='top', linespacing=1.45)
    ax.text(2, 2.6, '费用：佣金万 2.5（最低 5 元）、印花税 0.05%（卖出）、过户费 0.001%。\n'
                    '开盘越过涨跌停范围的跳空只能是除权：以开盘价为参考价自动复权（后复权，不用未来数据）。\n'
                    '每笔交易另算随机基准：同一只股票、同样的持有根数、随机的入场时刻。',
            fontsize=8.8, color=C['ink2'], va='top', linespacing=1.55)
    fig.suptitle('Step 10 回测：原文的操作程式（第三类买点买卖法 L79、利润最大定理 L49、稳妥的第二类买点法 L86）怎样按当下执行',
                 x=0.01, ha='left', fontsize=13.5, color=C['ink'], fontweight='bold')
    return save(fig, 'step10_rules.png')


# ============================================================================ Step 11：同级别分解
class _SP:
    """构造的线段端点（与 tests/test_step11_same_level.py 相同）：价格、原始K线序号。"""

    def __init__(self, k, price):
        self.price, self.raw_index, self.index = float(price), 10 * k, k


class _SSeg:
    def __init__(self, a, b, is_open=False):
        self.start, self.end, self.is_open = a, b, is_open
        self.high, self.low = max(a.price, b.price), min(a.price, b.price)
        self.is_confirmed = not is_open

    @property
    def direction(self):
        return Direction.UP if self.end.price > self.start.price else Direction.DOWN


class _SMacd:
    """力度 = 这段的幅度，weak 里列出的线段打对折（同测试里的 FakeMacd）：足够表达"创新高 + 力度弱 = 背驰"。"""
    label = '幅度'

    def __init__(self, segs, weak=()):
        self.amp = {(s.start.raw_index, s.end.raw_index): abs(s.end.price - s.start.price) for s in segs}
        for k in weak:
            if k < len(segs):
                s = segs[k]
                self.amp[(s.start.raw_index, s.end.raw_index)] *= 0.5
        n = 10 * len(segs) + 11
        self.dif, self.group, self.glast = [0.0] * n, list(range(n)), list(range(n))

    def force(self, a, b, d):
        v = self.amp.get((a, b), abs(b - a) / 10.0)
        return Force(d, a, b, d * v, b, d * v, b, v, v, b, 1)


SLK = {'上涨': C['up'], '下跌': C['down'], '盘整': C['muted']}


def sl_run(prices, weak=()):
    """线段一段段出现（最后一段进行中），每次都交给 SameLevelTracker——与当下一样；返回跟踪器、最后的线段、被推翻过的结束点。"""
    pts = [_SP(k, x) for k, x in enumerate(prices)]
    tr, ghosts, segs = SameLevelTracker(), [], []
    for n in range(3, len(prices) + 1):
        segs = [_SSeg(pts[k], pts[k + 1], k == n - 2) for k in range(n - 1)]
        ev = tr.update(segs, _SMacd(segs, weak), at=10 * n).event
        ghosts.extend((b.index, b.last) for b, a in ev.overturned)
    return tr, segs, ghosts


def sl_draw(ax, prices, tr, segs, ghosts=(), bc=(), fs=8.8, label_dy=None, label_at=None):
    """横轴 = 线段端点的序号。线段黑线（进行中点线）；同级别的走势类型 = 起点到终点的半透明粗线（上涨红、下跌青、盘整灰）；
    中枢蓝框（恰好三段，虚线 GG / DD）；分界点黑点；被推翻过的结束点橙色空心圈；bc：要标出 b、c、r 的段序号。"""
    lo, hi = ax.get_ylim()
    dy = (hi - lo) * 0.045 if label_dy is None else label_dy
    bg = dict(facecolor=C['surface'], edgecolor='none', pad=0.4, alpha=0.88)
    for k, s in enumerate(segs):
        ax.plot([k, k + 1], [prices[k], prices[k + 1]], color=C['ink'], lw=2.0, zorder=5, solid_capstyle='round',
                ls=(0, (1.2, 2.4)) if s.is_open else '-')
    U = tr.units
    for u in U:
        sp = u.spec
        e = u.last + 1
        col = SLK[u.kind]
        ax.plot([u.first, e], [prices[u.first], prices[e]], color=col, lw=12, alpha=0.30 if sp.end is not None else 0.16,
                solid_capstyle='round', zorder=2)
        for p in u.pivots:
            ax.add_patch(Rectangle((p.first, p.zd), 3, max(p.zg - p.zd, 0.08), facecolor=C['accent'], alpha=0.14,
                                   edgecolor=C['accent'], lw=1.5, zorder=1.5))
            if not p.minimal:
                for v in (p.dd, p.gg):
                    ax.plot([p.first, p.first + 3], [v, v], color=C['accent'], lw=1.0, ls=(0, (2, 2.5)), zorder=1.6)
        if sp.other is not None:
            q = sp.other
            ax.add_patch(Rectangle((q.first, q.zd), 3, q.zg - q.zd, facecolor=C['accent2'], alpha=0.10,
                                   edgecolor=C['accent2'], lw=1.5, ls=(0, (5, 3)), zorder=1.5))
        if sp.end is None:                                 # 最后一段还在进行，不标
            continue
        up = sp.direction > 0
        xm, ym = (u.first + e) / 2.0, (prices[u.first] + prices[e]) / 2.0
        if label_at and u.index in label_at:
            xm, ym = label_at[u.index]
        txt = '#%d %s · %s' % (u.index, u.kind if u.kind != '盘整' else ('↑盘整' if up else '↓盘整'), u.reason.label)
        ax.text(xm, ym - dy if up else ym + dy, txt, fontsize=fs, color=col if u.kind != '盘整' else C['ink2'],
                fontweight='bold', ha='center', va='top' if up else 'bottom', zorder=8, bbox=bg)
    for k, nm, col in bc:
        if 0 <= k < len(segs):
            ax.plot([k, k + 1], [prices[k], prices[k + 1]], color=col, lw=9, alpha=0.33, solid_capstyle='round', zorder=3)
            ax.text(k + 0.5 - 0.18, (prices[k] + prices[k + 1]) / 2.0, nm, fontsize=12.5, color=col, fontweight='bold',
                    style='italic', ha='right', va='center', zorder=8)
    ends = [U[0].first] + [u.last + 1 for u in U if u.spec.end is not None] if U else []
    for x in ends:
        ax.plot([x], [prices[x]], marker='o', markersize=8, color=C['ink'], markeredgecolor=C['surface'],
                markeredgewidth=1.2, zorder=9)
    for idx, last in ghosts:
        x = last + 1
        ax.plot([x], [prices[x]], marker='o', markersize=13, markerfacecolor='none', markeredgecolor=C['accent2'],
                markeredgewidth=2.2, zorder=9)


def step11_rules():
    """同级别分解的规则（L38 第3段、L42 答疑3、L43 第13段、L38 答疑12、2007-05-21 答疑4、L42 答疑16）：
    每个例子都是构造的线段，分解、结束原因、推翻都由 SameLevelTracker 逐段算出。"""
    fig = plt.figure(figsize=(17.5, 12.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 3, hspace=0.42, wspace=0.05, left=0.01, right=0.995, top=0.91, bottom=0.135)
    cases = [
        ('① 六段都重叠：3 + 3，两个盘整（L38 第3段）', (10, 20, 13, 18, 12, 17, 12.5, 16), (), (7, 23.5), None,
         '第三段没超过第一段的高点、三段重叠：最小的一段，\n在第三段结束；接着反向的三段同样（盘整+盘整）。\n'
         '标准分解（Step 6）会把这六段看成一个中枢的延伸。'),
        ('② 两个不延伸的中枢：一个趋势（L42 答疑3）', (10, 20, 15, 19, 16, 30, 25, 29, 26, 38, 33), (8,), (6, 44),
         ((4, 'b', DVB), (8, 'c', DVC)),
         'A、B 恰好三段、下上下（L23 答疑25），B 的 DD > A 的 GG；\nc 创新高、力度弱于 b：趋势背驰，在 c 的终点结束。\n'
         '橙圈：起初在第三段暂时结束，后来被越过——推翻、继续（L42 答疑16）。'),
        ('③ 中枢延伸出 6 段：拆成盘整，没有趋势（L42 答疑3）', (10, 20, 15, 19, 16, 19.5, 16.5, 30, 25, 29, 26, 38, 33), (10,),
         (6, 44), ((6, 'b', DVB), (10, 'c', DVC)),
         '与②相比中间多了两段：#0–#5 六段都重叠（标准分解里是中枢延伸），\n按 3+3 分成两个盘整；#6 起的一段只有一个中枢，c 盘整背驰。\n'
         '"如果其中有一个中枢延伸出6段，那就自然被分解成两个30分钟的盘整"。'),
        ('④ 离开段有力：看回头 r（L43 第13段）', (10, 20, 15, 26, 18, 35, 19, 25), (), (6, 41),
         ((0, 'b', DVB), (4, 'c', DVC), (5, 'r', C['accent'])),
         'r 回到中枢 [ZD, ZG]：在 c 的终点分开（回到中枢）；只碰到 [DD, GG]：\n同样分开（回到震荡区间）；不碰震荡区间：第三类买点，这段\n'
         '继续，下一个中枢从 r 开始找（虚线是另外两种回头）。'),
        ('⑤ 离开段不创新高：终点放在此前的高点', (10, 20, 15, 19, 16, 30, 25, 29, 26, 29.5, 27), (), (6, 36),
         ((4, 'b', DVB), (8, 'c', DVC)),
         'c 没超过 b 以来的最高点 30：结束；连接点放在高点上（#4 的终点，\n2007-05-21 答疑4），这一段仍有中枢。其后 #5–#7 自成最小的一段。\n'
         '三段没重叠（x4 不跌回 x1 的高点）就往后挪两段（L39 第4段）。'),
        ('⑥ 新中枢与前一个扩张："更大就分解成小的"（L38 答疑12）', (10, 20, 15, 26, 18, 35, 28, 34, 24, 30), (), (6, 41), None,
         '新中枢（橙框）的震荡区间与前一个中枢的重叠：在两者之间的最高点\n（#4 的终点 35）分开，新中枢属于下一段。'
         '不重叠才是趋势（②）。\n同级别分解里没有中枢的扩展、延伸。'),
    ]
    for j, (title, prices, weak, yl, bc, text) in enumerate(cases):
        ax = fig.add_subplot(gs[j // 3, j % 3])
        frame(ax, title, yl[0], yl[1], -0.7, len(prices) - 0.3 + (2.6 if j == 3 else 0))
        tr, segs, ghosts = sl_run(prices, weak)
        sl_draw(ax, prices, tr, segs, ghosts, bc or ())
        if j == 3:                                         # 另外两种回头：只碰震荡区间 / 不碰
            for y2, y3, lab in ((22, 30, '只碰 [DD, GG]'), (28, 33, '不碰：三买，继续')):
                ax.plot([5, 6, 7], [35, y2, y3], color=C['muted'], lw=1.6, ls=(0, (4, 3)), zorder=4)
                ax.text(7.08, y3, lab, fontsize=8.4, color=C['ink2'], va='center', ha='left')
            p = tr.units[0].pivots[0]
            ax.text(4.0, p.zd - 0.35, 'ZD %g' % p.zd, fontsize=8, color=C['accent'], va='top', ha='right')
            ax.text(4.0, p.gg + 0.2, 'GG %g' % p.gg, fontsize=8, color=C['accent'], va='bottom', ha='right')
        if j == 1:
            P0, P1 = tr.units[0].pivots
            ax.text(P0.first + 1.5, P0.gg + 0.5, 'A', fontsize=14, color=C['accent'], fontweight='bold', ha='center',
                    va='bottom')
            ax.text(P1.first + 1.5, P1.gg + 0.5, 'B', fontsize=14, color=C['accent'], fontweight='bold', ha='center',
                    va='bottom')
        ax.text(0.01, -0.02, text, fontsize=8.8, color=C['ink2'], va='top', ha='left', linespacing=1.55,
                transform=ax.transAxes)
    fig.text(0.01, 0.022, '横轴是线段端点的序号；粗线 = 同级别的走势类型（红 上涨、青 下跌、灰 盘整，最后一段进行中），蓝框 = 中枢'
                          '（不延伸，恰好三段），黑点 = 分界点，橙色空心圈 = 当下暂时结束、后来被越过而推翻的结束点；\n'
                          'b / c = 比较力度的进入段 / 离开段（力度这里用幅度代替，标了背驰的段打对折）。每个例子的线段一段段出现，'
                          '每次都交给 SameLevelTracker——分解、结束原因、推翻都是程序算的。',
             fontsize=9, color=C['ink2'], ha='left', va='bottom', linespacing=1.6)
    fig.suptitle('Step 11 同级别分解：不定义中枢延伸，允许盘整+盘整（L38 第5段）；分在哪里看背驰、盘整背驰（L38 答疑11）',
                 x=0.01, ha='left', fontsize=13.5, color=C['ink'], fontweight='bold')
    return save(fig, 'step11_rules.png')


# ============================================================================ 专题 2：L25 第7段的 30 分钟策略
def _t02_box(ax, x0, x1, zd, zg, name, col=None, fs=13, rng=True):
    col = col or C['accent']
    ax.add_patch(Rectangle((x0, zd), x1 - x0, zg - zd, facecolor=col, alpha=0.12, edgecolor=col, lw=1.8, zorder=1))
    ax.text(x0 + 0.8, zd + 0.08, name, color=col, fontsize=fs, fontweight='bold', va='bottom', zorder=6)
    if rng:
        ax.text(x0, zd - 0.12, '[%g, %g]' % (zd, zg), color=col, fontsize=8.4, va='top', ha='left', zorder=6)


def _t02_hline(ax, x0, x1, y, text, col=None, va='bottom', ha='left', dx=0.5, fs=8.6):
    col = col or C['violet']
    ax.plot([x0, x1], [y, y], color=col, lw=1.1, ls=(0, (5, 3)), zorder=3)
    if text:
        ax.text(x0 + dx if ha == 'left' else x1 - dx, y + (0.1 if va == 'bottom' else -0.1), text, color=col,
                fontsize=fs, va=va, ha=ha, zorder=6)


def topic02_rules():
    """专题 2 的程式：30 分钟级别（递归出来的）的二买、第一个中枢的三买入场，X0 / E3 / XN / XS / E1 出场，背驰出场后的回补。"""
    fig = plt.figure(figsize=(16, 12.6), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1], hspace=0.22, wspace=0.06, left=0.02, right=0.99, top=0.915,
                          bottom=0.03)
    down = [(0, 20.0), (10, 14.2), (18, 16.8), (30, 10.0)]
    zd, zg = 12.6, 14.6
    # ---- ① 入场
    ax = fig.add_subplot(gs[0, 0])
    frame(ax, '① 入场：二买（依据一买）、第一个中枢的三买；成立后下一根开盘买，离点位不远才买', 4.6, 21.4, -3, 104)
    _t02_box(ax, 42, 70, zd, zg, 'A')
    _bt_path(ax, down)
    _bt_path(ax, [(30, 10.0), (42, 15.0), (52, 12.0), (62, 14.6), (70, 12.6), (80, 18.0), (88, 15.4)])
    _bt_path(ax, [(88, 15.4), (100, 19.6)], ls=(0, (6, 3)))
    for x, y, t, ha in ((36, 12.6, 'u1', 'right'), (47, 13.7, 'd1', 'left'), (75, 15.4, '离开', 'right'),
                        (84.6, 16.9, '回试', 'left')):
        ax.text(x, y, t, fontsize=10, color=C['ink2'], ha=ha, style='italic')
    _bt_mark(ax, 30, 10.0, True, '一买（下跌趋势背驰）', ha='center', hollow=True)
    _bt_mark(ax, 52, 12.0, True, '', ha='center')
    ax.text(52.5, 10.85, '二买：一买之后第一次回试，\n不跌破一买（跌破的不做）', fontsize=8.8, color=C['up'], fontweight='bold',
            ha='left', va='top', linespacing=1.35)
    _bt_mark(ax, 88, 15.4, True, '', ha='center')
    ax.text(89.2, 14.55, '三买：回试不回 ZG\n（只做第一个中枢的）', fontsize=8.8, color=C['up'], fontweight='bold',
            ha='left', va='top', linespacing=1.35)
    _t02_hline(ax, 42, 58, 15.0, 'u1 的高点：二买的"不远"', va='bottom')
    _t02_hline(ax, 56, 102, 18.0, '离开段的高点：三买的"不远"', va='bottom', ha='left')
    _bt_fill(ax, 55.2, 13.3, True, '', ha='left')
    _bt_fill(ax, 91.4, 16.6, True, '', ha='left')
    ax.annotate('d1 那段次级别走势结束 = 二买成立\n→ 下一根开盘买入', (55.4, 13.45), xytext=(16, 19.4), fontsize=8.6,
                color=C['accent'], fontweight='bold', ha='left', va='bottom', linespacing=1.35,
                arrowprops=dict(arrowstyle='-|>', color=C['accent'], lw=1.0))
    ax.text(0, 4.7, '这里的"次级别走势"是递归出来的 5 分钟级别的走势（Step 9），30 分钟级别的买点要等它走完才成立，所以买入价比点位高。\n'
                    '离点位不远（L49 第7段）：现价已越过虚线，点位之后的向上已经走出来了，不追（FAR）。同一个中枢 / 同一个一买只做一次\n'
                    '（卖出后另起的三买、二买不再买，AGAIN；L79 第15段）。',
            fontsize=8.6, color=C['ink2'], va='bottom', linespacing=1.5)
    # ---- ② 第一段向上：E1 / 持有；X0
    ax = fig.add_subplot(gs[0, 1])
    frame(ax, '② 入场后第一段向上：越不过 → E1；越过 → 中枢上移，持有到背驰。收盘跌回 ZG → X0', 4.6, 22.6, -3, 118)
    _t02_box(ax, 42, 70, zd, zg, 'A', rng=False)
    _bt_path(ax, [(30, 10.0), (42, 15.0), (52, 12.0), (62, 14.6), (70, 12.6), (80, 18.0), (88, 15.4)])
    _bt_mark(ax, 88, 15.4, True, '三买', ha='center')
    _t02_hline(ax, 80, 116, 18.0, '离开段的高点 18', va='bottom', ha='right')
    _bt_path(ax, [(88, 15.4), (98, 17.3), (104, 16.0)], color=C['accent2'], lw=2.2)
    _bt_fill(ax, 104, 16.0, False, 'E1：第一段向上没越过 18，\n或越过了但对离开段盘整背驰', ha='left', dx=1.2, fs=8.5)
    _bt_path(ax, [(88, 15.4), (100, 20.6), (106, 19.2), (112, 20.2)], color=C['up'], lw=2.0, ls=(0, (6, 3)))
    ax.text(98.5, 20.9, '越过、力度不弱（E1+）：\n中枢上移，不做短差', fontsize=8.6, color=C['up'], ha='right', va='bottom',
            linespacing=1.35)
    _bt_path(ax, [(88, 15.4), (95, 16.2), (104, 14.0)], color=C['down'], lw=2.0, ls=(0, (1.5, 2.2)))
    _bt_fill(ax, 104, 14.0, False, 'X0：30 分钟K线收盘跌回\nZG 之下（二买：跌破一买）', ha='left', dx=1.2, fs=8.5)
    _t02_hline(ax, 70, 116, zg, '', col=C['down'])
    ax.text(0, 4.7, 'E1 只看入场后的第一段向上（L79 第12段；"稳妥的第二类买点法" L86 第21段）。越过之后是中枢上移，"一定要持有到该上移的\n'
                    '走势出现背驰"（L79 第13段），"中枢上移中不存在理论上的短差机会"（L49）。X0 只在 30 分钟K线收盘时检查（10:00、10:30、\n'
                    '11:00、11:30、13:30、14:00、14:30、15:00）：盘中刺破不算。E3：30 分钟级别的二卖、三卖成立，全部卖出（L49 第9段）。',
            fontsize=8.6, color=C['ink2'], va='bottom', linespacing=1.5)
    # ---- ③ 背驰出场与回补
    ax = fig.add_subplot(gs[1, 0])
    frame(ax, '③ 两个中枢的上涨：c 背驰 → XN（区间套）或 XS（30 分钟一卖）；回拉不回 B → B3R 回补', 4.6, 25.2, -3, 172)
    _t02_box(ax, 42, 70, zd, zg, 'A', rng=False)
    _bt_path(ax, [(30, 10.0), (42, 15.0), (52, 12.0), (62, 14.6), (70, 12.6), (80, 18.0), (88, 15.4)])
    pathB = [(88, 15.4), (100, 21.0), (108, 18.2), (116, 20.2), (124, 18.6), (140, 22.6)]
    _bt_path(ax, pathB)
    _t02_box(ax, 100, 124, 18.6, 20.2, 'B', rng=False)
    _bt_path(ax, [(140, 22.6), (150, 20.6)])
    _bt_path(ax, [(150, 20.6), (162, 24.2)], ls=(0, (6, 3)))
    ax.text(93, 18.6, 'b', fontsize=14, color=DVB, fontweight='bold', style='italic', ha='right')
    ax.text(131, 21.3, 'c', fontsize=14, color=DVC, fontweight='bold', style='italic', ha='right')
    _bt_mark(ax, 88, 15.4, True, '三买', ha='center')
    _bt_mark(ax, 140, 22.6, False, '', ha='center')
    ax.text(139, 23.25, 'c 创新高，黄白线 / 柱子面积弱于 b：背驰', fontsize=8.6, color=C['down'], fontweight='bold', ha='right',
            va='bottom')
    _bt_fill(ax, 141.5, 22.0, False, 'XN', ha='left', dx=1.0)
    _bt_fill(ax, 145.5, 21.3, False, 'XS', ha='left', dx=1.0)
    _bt_mark(ax, 150, 20.6, True, 'B3R：回拉不回 B（ZG 20.2）\n= B 的三买，回补（L24 第10段）', ha='center', fs=8.5)
    _bt_fill(ax, 153.2, 21.6, True, '', ha='left')
    _t02_hline(ax, 124, 154, 20.2, '', col=C['up'])
    ax.text(0, 4.7, 'XN：c 还在走的时候，30 分钟级别的 c 是背驰段，往下 5 分钟、1 分钟在同一个极值上也都是背驰段（区间套，L27 第5段、L61\n'
                    '第5–7段），1 分钟的一卖或盘卖一成立就先出来——比等 30 分钟那段走完早得多。XS：没套上，就等 30 分钟级别的一卖、盘卖成立\n'
                    '（c 那段 5 分钟走势走完）。两种出场都记下 B，之后 B 的三买就回补（"回跌不重新跌回，就在次级别的第一类买点回补"）。',
            fontsize=8.6, color=C['ink2'], va='bottom', linespacing=1.5)
    # ---- ④ 每根K线的检查顺序
    ax = fig.add_subplot(gs[1, 1])
    frame(ax, '④ 逐根执行：每根 1 分钟K线收盘后，分析器先更新到这根，程式再按下面的顺序检查', 0, 10, 0, 100)
    rows = [
        ('空仓', '30 分钟级别刚成立的买点：B2（依据一买、不低于一买）、B3（第一个中枢）、B3R（记下的 B）', C['up']),
        ('', '→ 离点位远（FAR）、同一个依据买过（AGAIN）就不买；否则下一根开盘买入（满仓一只）', C['ink2']),
        ('持仓', '0. 买单一天没成交：作废（IN-）；三买被改动、同一个中枢上另起：跟到新点（MV）', C['ink2']),
        ('', '1. X0  30 分钟K线收盘跌回 ZG 之下 / 跌破一买（stop=False 时改为 E4：依据失效、撤销）', C['down']),
        ('', '2. E3  30 分钟二卖、三卖成立', C['down']),
        ('', '3. XN  区间套：30 → 5 → 1 分钟都是背驰段，1 分钟一卖 / 盘卖成立', C['down']),
        ('', '4. XS  30 分钟一卖 / 盘卖成立', C['down']),
        ('', '5. E1  入场后第一段向上越不过前一段向上的高点，或盘整背驰（只看这一段）', C['down']),
        ('成交', '卖单下一根开盘成交（T+1：当天买的第二天才能卖；跌停卖不出就留着）', C['ink2']),
    ]
    y = 9.45
    for head, text, col in rows:
        if head:
            ax.text(2, y, head, fontsize=10, color=C['ink'], fontweight='bold', va='top')
        ax.text(11, y, text, fontsize=9.2, color=col, va='top', fontweight='bold' if col != C['ink2'] else 'normal')
        y -= 0.84
    ax.text(2, 0.7, '对照（同一套数据一起跑）：-n 不用区间套、-f 不看远近、-r 不回补、-s 不用 X0；L25B3 / L25B2 只用一种入场；\n'
                     'Step 10 的 B3@30分钟（三买买卖法，E1–E4）与 B3+x@30分钟（加区间套出场）；买入持有。费用、成交规则同 Step 10。',
            fontsize=8.8, color=C['ink2'], va='bottom', linespacing=1.55)
    fig.suptitle('专题 2：L25 第7段在递归出的 30 分钟级别上的程式——二买 / 第一个中枢的三买入场，背驰出场，回拉不回 B 就回补',
                 x=0.01, ha='left', fontsize=13.5, color=C['ink'], fontweight='bold')
    return save(fig, 'topic02_rules.png')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:]
    for f in (step01_rules, step02_patterns, step02_hidden_extreme, step03_rules, step03_steps, step03_edge_cases,
              step03_l91_states, step04_two_cases, step04_inclusion, step04_special, step05_definition,
              step05_third_points, step05_relations, step06_rules, topic_l25_schematic, step07_rules,
              step07_outcomes, step07_nesting, step08_classes, step08_second, step08_third, step09_recursion, step09_pairs,
              step10_rules, step11_rules, topic02_rules):
        if not only or any(f.__name__.startswith(x) for x in only):
            print(f())
