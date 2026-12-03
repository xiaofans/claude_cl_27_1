# -*- coding: utf-8 -*-
"""
Step 9 演示：多级别联立与区间套（1 / 5 / 30 分钟，同一份 1 分钟数据逐根推进）。

    python examples/step09_multilevel_demo.py                               # 默认 300308.SZ：30 分钟盘卖 658.8 的区间套
    python examples/step09_multilevel_demo.py --pick matrix                 # L91 笔状态矩阵：5 分钟一笔转向前后的"病情"
    python examples/step09_multilevel_demo.py --code 600155.SH --top 5min   # 从 5 分钟的背驰点往下套
    python examples/step09_multilevel_demo.py --list                        # 只打印，不画图
    python examples/step09_multilevel_demo.py --upto 50000                  # 只喂到第 50000 根 1 分钟K线，看那一刻的当下

做四件事：
    1. 逐根跑一遍（MultiLevelAnalyzer：1 分钟K线喂进来，5、30 分钟K线走完一根就喂一根，没有未来函数）；
    2. 打印：各级的规模、当下的状态（describe_now：L91 笔状态矩阵、相邻两级的组合、各级中枢位置、区间套）、
       每个背驰点往下逐级同一个极值上的背驰点及成立时刻；L91 第13段、L102 第11段的检验；
    3. 画 docs/img/step09_<代码>_nest.png（--pick nest，默认）：上面几栏是从大到小的各级——每一栏只画上一级 c 的范围，
       橙色是这一级的离开 c、紫色是进入段 b、蓝框是中枢；最下面一栏是各级的点在什么时候出现、成立、确认（横轴是 1 分钟K线）；
       或者 docs/img/step09_<代码>_matrix.png（--pick matrix）：5 分钟、1 分钟的K线与笔，下面是三级的 L91 笔状态色带
       和相邻两级组合的阶段（L91 第14–16段）；
    4. 当下：数据最后一根K线收盘时的 describe_now。
"""
import argparse
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop.core.multilevel import STAGE_LABEL, STATE_WORD, diagnose  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.multilevel import MultiLevelAnalyzer  # noqa: E402
from chanlun_oop.viz.style import LIGHT, setup_matplotlib  # noqa: E402

C = LIGHT
STATE_COLOR = {(1, 1): '#e34948', (1, 0): '#f2a7a6', (-1, 1): '#119a6a', (-1, 0): '#8fd3b9'}
STAGE_COLOR = {'calm': '#d9d8d2', 'warn': '#f6d28a', 'alert': '#f0a35a', 'sick': '#d9534f', 'hold': '#9db8de',
               'turning': '#6f8fc8'}


def num(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def when(ml, i):
    return str(ml.time_of(i))[5:16]


# ============================================================================ 坐标：各级的结构画在 1 分钟K线的序号上
def pt_x(ml, lv, pt):
    """分型（端点）在 1 分钟K线上的位置：顶取那根K线里最高价出现的那一分钟，底取最低价。"""
    top = getattr(pt, 'is_top', None)
    if top is None:
        top = True
    return ml.extreme_base(lv, pt.raw_index, -1 if top else 1, pt.price)


def draw_bars(ax, ml, lv, x0, x1, alpha=1.0):
    from matplotlib.collections import LineCollection
    an = ml[lv]
    k0, k1 = ml.level_index(lv, x0), min(ml.level_index(lv, x1), len(an.raw_bars) - 1)
    segs, lows, highs = [], [], []
    for k in range(k0, k1 + 1):
        a, b = ml.bar_span(lv, k)
        x = (a + b) / 2.0
        bar = an.raw_bars[k]
        segs.append([(x, bar.low), (x, bar.high)])
        lows.append(bar.low)
        highs.append(bar.high)
    n = max(1, k1 - k0 + 1)
    ppx = ax.figure.get_figwidth() * ax.figure.dpi * 0.85 / n
    lw = max(0.6, min(5.0, ppx * 0.55 * 72 / ax.figure.dpi))
    ax.add_collection(LineCollection(segs, colors=C['raw'], linewidths=lw, alpha=alpha, zorder=2))
    return (min(lows), max(highs)) if lows else (0, 1)


def draw_segments(ax, ml, lv, x0, x1, lw=2.2, color=None):
    for s in ml[lv].segments:
        a, b = pt_x(ml, lv, s.start), pt_x(ml, lv, s.end)
        if b < x0 or a > x1:
            continue
        ls = {'confirmed': '-', 'ended': (0, (6, 3))}.get(s.status.value, (0, (1.4, 2.4)))
        ax.plot([a, b], [s.start.price, s.end.price], color=color or C['ink'], lw=lw, ls=ls, zorder=6,
                solid_capstyle='round')


def draw_pivots(ax, ml, lv, x0, x1, label=True):
    from matplotlib.patches import Rectangle
    for P in ml[lv].pivots:
        a, b = pt_x(ml, lv, P.start), pt_x(ml, lv, P.end)
        if b < x0 or a > x1:
            continue
        h = max(P.zg - P.zd, 1e-6)
        ax.add_patch(Rectangle((a, P.zd), b - a, h, facecolor=C['accent'], alpha=0.1, edgecolor='none', zorder=1.5))
        ax.add_patch(Rectangle((a, P.zd), b - a, h, facecolor='none', edgecolor=C['accent'], lw=1.3, zorder=7))
        if label:
            ax.annotate('#%d' % P.index, (max(a, x0), P.zg), xytext=(2, 2), textcoords='offset points', fontsize=8,
                        color=C['accent'], va='bottom', zorder=9)


def leg_line(ax, ml, lv, leg, color, lw=9, alpha=0.35):
    a, b = pt_x(ml, lv, leg.start), pt_x(ml, lv, leg.end)
    ax.plot([a, b], [leg.start.price, leg.end.price], color=color, lw=lw, alpha=alpha, zorder=4, solid_capstyle='round')


def time_ticks(ax, ml, x0, x1, n=6):
    step = max(1, (x1 - x0) // n)
    xs = list(range(x0, x1 + 1, step))
    ax.set_xticks(xs)
    ax.set_xticklabels([when(ml, x) for x in xs], fontsize=8.5, color=C['muted'])


def style(ax, title=''):
    ax.set_facecolor(C['surface'])
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color(C['axis'])
    ax.tick_params(colors=C['muted'], labelsize=8.5)
    ax.grid(axis='y', color=C['grid'], lw=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, loc='left', fontsize=10.5, color=C['ink2'], pad=6)


# ============================================================================ 打印
def print_chains(ml):
    print('\n各级的背驰点往下（同一个极值上的背驰点；lag = 从极值到成立隔了多少根 1 分钟K线）：')
    for f in reversed(ml.freqs[1:]):
        for p in ml[f].bsps:
            if p.kind.cls not in (0, 1) or not p.was_ended:
                continue
            ch = ml.chain(f, p)
            print('  %-5s %s %-8s %s  %s' % (f, p.kind.short, num(p.price), when(ml, ch[0].extreme), '  →  '.join(
                '%s %s lag %s' % (n.level, n.point.kind.short, n.lag if n.lag is not None else '—') for n in ch)))


def print_checks(ml):
    for hi, lo in ml.adjacent():
        tc = ml.turn_checks(hi, lo)
        top = Counter(t.verdict for t in tc if t.kind == 'top')
        turn = Counter(t.verdict for t in tc if t.kind == 'turn')
        eps, lives = ml.sweep(hi, lo)
        last = Counter(x.last for x in lives if x.end is not None)
        print('  %s 对 %s：(d,1)→(d,0) %s；转向 %s；转向前最后的阶段 %s' % (hi, lo, dict(top), dict(turn), dict(last)))


# ============================================================================ 区间套图
def pick_point(ml, top, nth=1):
    """挑一个背驰点：链最深的优先，其次是成立过、结局已定的。"""
    cands = []
    for p in ml[top].bsps:
        if p.kind.cls not in (0, 1) or not p.was_ended:
            continue
        ch = ml.chain(top, p)
        cands.append((-len(ch), 0 if p.is_live else 1, -(p.final or 0), p.index, p, ch))
    cands.sort(key=lambda x: x[:4])
    if not cands:
        return None, None
    _, _, _, _, p, ch = cands[min(nth, len(cands)) - 1]
    return p, ch


def nest_figure(ml, code, top, p, ch, out):
    plt = setup_matplotlib()
    n = len(ch)
    fig = plt.figure(figsize=(15.5, 4.1 * n + 3.0), facecolor=C['surface'])
    gs = fig.add_gridspec(n + 1, 1, height_ratios=[3.0] * n + [1.25], hspace=0.42)
    side = p.side
    word = '买' if side > 0 else '卖'
    fig.suptitle('%s 跨周期区间套（L27 第5段）：%s %s 往下逐级找同一个极值上的背驰段\n'
                 '每一栏只画上一级 c 的范围；橙 = 这一级的离开 c，紫 = 进入段 b，蓝框 = 中枢；最下面：各级的点什么时候成立' % (
                     code, top, p.label()), x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    ext = ch[0].extreme
    windows = []
    for k, node in enumerate(ch):
        lv, q = node.level, node.point
        rec = q.record
        c0 = pt_x(ml, lv, rec.c.start) if rec is not None else ext
        if k == 0:
            b0 = pt_x(ml, lv, rec.last.b.start) if rec is not None and rec.last is not None else c0
            x0 = min(b0, pt_x(ml, lv, rec.pivot.start)) if rec is not None else ext
            x0 = max(x0, c0 - int(1.6 * (ext - c0)))                    # b、B 太长时只画靠近 c 的一部分
            span = ext - x0
            x1 = min(len(ml.raw_bars) - 1, ext + max(int(span * 0.3), 60))
        else:
            px0, px1 = windows[-1][2], windows[-1][3]                 # 上一级 c 的范围
            P = rec.pivot if rec is not None else None
            x0 = min(px0, pt_x(ml, lv, P.start)) if P is not None else px0
            x0 = max(x0, windows[-1][0])
            x1 = min(windows[-1][1], ext + max(int((ext - x0) * 0.5), 30))
        windows.append((x0, x1, c0, ext))
    for k, (node, (x0, x1, c0, _)) in enumerate(zip(ch, windows)):
        lv, q = node.level, node.point
        rec = q.record
        ax = fig.add_subplot(gs[k, 0])
        style(ax, '%s：%s（中枢 #%d 向%s离开）' % (lv, q.label(), rec.pivot.index, '下' if rec.direction < 0 else '上')
              if rec is not None else lv)
        lo, hi = draw_bars(ax, ml, lv, x0, x1)
        sp = hi - lo
        ax.set_xlim(x0, x1)
        ax.set_ylim(lo - sp * 0.12, hi + sp * 0.32)
        draw_pivots(ax, ml, lv, x0, x1)
        draw_segments(ax, ml, lv, x0, x1, lw=2.0 if lv != ml.base else 1.4)
        if rec is not None:
            leg_line(ax, ml, lv, rec.c, C['accent2'])
            if rec.last is not None and k == 0:
                leg_line(ax, ml, lv, rec.last.b, C['violet'])
        if k + 1 < len(ch):                                            # 下一栏的范围：这一级 c 的区间
            ax.axvspan(c0, ext, color=C['accent2'], alpha=0.06, zorder=0.5)
        y = q.price + (sp * 0.035 if side < 0 else -sp * 0.035)
        ax.plot([node.extreme], [y], marker='v' if side < 0 else '^', markersize=12,
                markerfacecolor=C['down'] if side < 0 else C['up'], markeredgecolor='white', zorder=11, ls='none')
        cp = rec.last if rec is not None else None
        lines = ['%s %s：%s' % (lv, q.label(), q.status_text())]
        if cp is not None:
            lines.append('c 对 b：%s；%s' % (cp.kind.label, cp.force_text()))
        lines.append('点位在 %s，成立于 %s（极值后 %s 根 1 分钟K线）' % (
            when(ml, node.extreme), when(ml, node.ended) if node.ended is not None else '—',
            node.lag if node.lag is not None else '—'))
        txt = '\n'.join(_wrap(s, 96) for s in lines)
        ax.text(0.01, 0.97, txt, transform=ax.transAxes, fontsize=8.4, va='top', ha='left', color=C['ink'],
                linespacing=1.4, zorder=12, bbox=dict(boxstyle='round,pad=0.4', facecolor=C['surface'],
                                                      edgecolor=C['down'] if side < 0 else C['up'], lw=1.2, alpha=0.95))
        time_ticks(ax, ml, x0, x1)
    # ---- 成立时刻
    ax = fig.add_subplot(gs[n, 0])
    style(ax, '各级的点什么时候出现、成立、确认（横轴：1 分钟K线；细条 候选、中条 已成立、粗条 已确认）')
    end = max((ml.base_index(nd.level, nd.point.confirmed_at) if nd.point.confirmed_at is not None else
               nd.ended or ext) for nd in ch)
    x0, x1 = ext - max(10, (end - ext) // 12), end + max(10, (end - ext) // 10)
    for r, nd in enumerate(ch):
        q, lv = nd.point, nd.level
        y = -r
        f0 = ml.base_index(lv, q.first_at)
        e0 = nd.ended
        c0 = ml.base_index(lv, q.confirmed_at) if q.confirmed_at is not None else None
        col = C['down'] if side < 0 else C['up']
        ax.plot([nd.extreme, f0], [y, y], color=col, lw=1, ls=(0, (1, 1.6)), zorder=2)
        ax.plot([f0, e0 if e0 is not None else x1], [y, y], color=col, lw=2.2, alpha=0.5, solid_capstyle='butt')
        if e0 is not None:
            ax.plot([e0, c0 if c0 is not None else x1], [y, y], color=col, lw=4.5, alpha=0.65, solid_capstyle='butt')
        if c0 is not None:
            ax.plot([c0, min(x1, c0 + (x1 - x0) // 40)], [y, y], color=col, lw=7, alpha=0.9, solid_capstyle='butt')
        ax.plot([nd.extreme], [y], marker='o', color=col, markersize=6, zorder=5)
        ax.annotate('%s %s %s  成立：极值后 %s 根' % (lv, q.kind.short, num(q.price), nd.lag if nd.lag is not None else '—'),
                    (e0 if e0 is not None else f0, y), xytext=(6, 6), textcoords='offset points', fontsize=9,
                    color=col, fontweight='bold', va='bottom')
    ax.set_ylim(-len(ch) + 0.4, 0.9)
    ax.set_yticks([])
    ax.set_xlim(x0, x1)
    time_ticks(ax, ml, x0, x1)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    fig.savefig(out, dpi=150, facecolor=C['surface'], bbox_inches='tight', pad_inches=0.25)
    plt.close(fig)
    return out


def _wrap(s, n):
    out = []
    while len(s) > n:
        k = max(s.rfind('；', 0, n), s.rfind('，', 0, n))
        k = k + 1 if k > n // 3 else n
        out.append(s[:k])
        s = s[k:]
    out.append(s)
    return '\n'.join(out)


# ============================================================================ L91 矩阵图
def stage_changes(ml, hi, lo, a, b):
    """基础K线 [a, b] 里相邻两级组合的阶段变了几次。"""
    M = ml.matrix
    ats = sorted({c.at for c in M.by_level[hi] + M.by_level[lo] if a <= c.at <= b})
    n, prev = 0, None
    for x in [a] + ats:
        p = diagnose(hi, lo, M.state_at(hi, x), M.state_at(lo, x))
        st = p.stage if p is not None else None
        if prev is not None and st != prev:
            n += 1
        prev = st
    return n


def pick_life(ml, hi, lo, nth=1):
    """挑大一级的一笔：按 L91 第14–15段依次经过两级同向、小警告、重要警告、欲病向已病发展，再转向；
    阶段变化少（好看清楚）、长度适中的优先。"""
    eps, lives = ml.sweep(hi, lo)
    want = ('calm', 'warn', 'alert', 'sick')
    cands = []
    for x in lives:
        if x.end is None or x.stages[:4] != want or x.last != 'sick' or not 300 <= x.end - x.start <= 3000:
            continue
        cands.append((stage_changes(ml, hi, lo, x.start, x.end), abs(x.end - x.start - 1200), x.start, x))
    cands.sort(key=lambda t: t[:3])
    if not cands:
        return None
    return cands[min(nth, len(cands)) - 1][3]


def matrix_figure(ml, code, life, out, hi='5min', lo='1min'):
    from matplotlib.patches import Rectangle
    plt = setup_matplotlib()
    span = life.end - life.start
    x0, x1 = life.start - span // 3, life.end + span // 2
    fig = plt.figure(figsize=(15.5, 10.5), facecolor=C['surface'])
    gs = fig.add_gridspec(3, 1, height_ratios=[2.6, 2.6, 1.7], hspace=0.38)
    fig.suptitle('%s L91 笔状态矩阵：%s 一笔从延伸到转向，%s 先变（L91 第13–15段、L102 第11段）\n'
                 '下面的色带：三级的笔状态，以及 %s 对 %s 的组合（小警告 → 重要警告 → 欲病向已病发展 → 已病）' % (
                     code, hi, lo, hi, lo), x=0.01, ha='left', fontsize=13, color=C['ink'], fontweight='bold')
    for row, lv in enumerate((hi, lo)):
        ax = fig.add_subplot(gs[row, 0])
        style(ax, '%s：K线（灰）、笔（细黑）、线段（粗黑）' % lv)
        lo_, hi_ = draw_bars(ax, ml, lv, x0, x1)
        sp = hi_ - lo_
        ax.set_xlim(x0, x1)
        ax.set_ylim(lo_ - sp * 0.1, hi_ + sp * 0.12)
        for s in ml[lv].strokes:
            a, b = pt_x(ml, lv, s.start), pt_x(ml, lv, s.end)
            if b < x0 or a > x1:
                continue
            ax.plot([a, b], [s.start.price, s.end.price], color=C['ink2'], lw=1.0, zorder=5)
        draw_segments(ax, ml, lv, x0, x1, lw=2.2)
        ax.axvspan(life.start, life.end, color=C['accent'], alpha=0.05, zorder=0.4)
        time_ticks(ax, ml, x0, x1)
    ax = fig.add_subplot(gs[2, 0])
    style(ax, '笔状态色带：红 (1,1)、浅红 (1,0)、绿 (-1,1)、浅绿 (-1,0)；最下面一行是 %s 对 %s 的阶段' % (hi, lo))
    rows = list(reversed(ml.freqs)) + ['stage']
    M = ml.matrix
    for r, lv in enumerate(rows):
        y = len(rows) - 1 - r
        if lv == 'stage':
            ev = sorted([(c.at, c.level) for c in M.by_level[hi] + M.by_level[lo] if x0 <= c.at <= x1])
            cuts = [x0] + [a for a, _ in ev] + [x1]
            for a, b in zip(cuts, cuts[1:]):
                if b <= a:
                    continue
                p = diagnose(hi, lo, M.state_at(hi, a), M.state_at(lo, a))
                if p is None:
                    continue
                ax.add_patch(Rectangle((a, y - 0.38), b - a, 0.76, facecolor=STAGE_COLOR[p.stage], edgecolor='none'))
            ax.text(x0, y, '%s/%s 阶段 ' % (hi, lo), ha='right', va='center', fontsize=8.5, color=C['ink2'])
            continue
        ch = [c for c in M.by_level[lv] if x0 <= c.at <= x1]
        cuts = [x0] + [c.at for c in ch] + [x1]
        for a, b in zip(cuts, cuts[1:]):
            s = M.state_at(lv, a)
            if s is None or b <= a:
                continue
            ax.add_patch(Rectangle((a, y - 0.38), b - a, 0.76, facecolor=STATE_COLOR[(int(s.direction), s.phase)],
                                   edgecolor='none'))
        ax.text(x0, y, '%s ' % lv, ha='right', va='center', fontsize=8.5, color=C['ink2'])
    ax.set_xlim(x0, x1)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_yticks([])
    ax.axvline(life.end, color=C['ink'], lw=1.2, ls=(0, (2, 2)))
    ax.annotate('%s 转向（已病）' % hi, (life.end, len(rows) - 0.5), xytext=(4, 0), textcoords='offset points',
                fontsize=8.5, color=C['ink'], va='top')
    from matplotlib.patches import Patch
    hs = [Patch(facecolor=STAGE_COLOR[k], label=STAGE_LABEL[k].split('：')[0].split('（')[0]) for k in
          ('calm', 'warn', 'alert', 'sick', 'hold', 'turning')]
    lg = ax.legend(handles=hs, loc='lower center', bbox_to_anchor=(0.5, -0.62), ncol=6, fontsize=8.5, frameon=False)
    for t in lg.get_texts():
        t.set_color(C['ink2'])
    time_ticks(ax, ml, x0, x1)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    fig.savefig(out, dpi=150, facecolor=C['surface'], bbox_inches='tight', pad_inches=0.25)
    plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='300308.SZ')
    ap.add_argument('--freqs', default='1min,5min,30min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根 1 分钟K线（模拟当下），默认全部')
    ap.add_argument('--pick', default='nest', choices=['nest', 'matrix'])
    ap.add_argument('--top', default='', help='区间套从哪一级开始（默认最大一级）')
    ap.add_argument('--nth', type=int, default=1)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    freqs = tuple(a.freqs.split(','))
    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, freqs[0])
    if a.upto:
        df = df.iloc[:a.upto + 1]
    ml = MultiLevelAnalyzer.from_dataframe(df, freqs, symbol=a.code)
    print(ml)
    for f in freqs:
        s = ml[f].summary()
        print('  %-5s K线 %d、笔 %d、线段 %d、中枢 %d、买卖点 %d，成立过 %s' % (f, s['raw_bars'], s['strokes'], s['segments'],
                                                             s['pivots'], s['bsps'], s['bsps_ended']))
    print_chains(ml)
    print('\nL91 第13段、L102 第11段、第14–15段：')
    print_checks(ml)
    print('\n' + ml.describe_now())
    if a.list:
        return
    tag = a.code.replace('.', '')
    if a.pick == 'nest':
        top = a.top or freqs[-1]
        p, ch = pick_point(ml, top, a.nth)
        if p is None:
            print('\n%s 没有成立过的背驰点' % top)
            return
        out = a.out or os.path.join(a.img, 'step09_%s_nest%s.png' % (tag, '' if top == freqs[-1] else '_' + top))
        print('\n图：', nest_figure(ml, a.code, top, p, ch, out))
    else:
        hi, lo = (freqs[2], freqs[1]) if len(freqs) >= 3 else (freqs[1], freqs[0])
        life = pick_life(ml, hi, lo, a.nth)
        if life is None:
            print('\n没有合适的一笔')
            return
        out = a.out or os.path.join(a.img, 'step09_%s_matrix.png' % tag)
        print('\n图：', matrix_figure(ml, a.code, life, out, hi, lo))


if __name__ == '__main__':
    main()
