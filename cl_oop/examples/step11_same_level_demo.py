# -*- coding: utf-8 -*-
"""
Step 11 演示：同级别分解（Step 9 递归出的 5 分钟级别：1 分钟走势类型的连接 → 5 分钟同级别的走势类型）。

    python examples/step11_same_level_demo.py                                 # 默认 300308.SZ 5 分钟级别，本地数据
    python examples/step11_same_level_demo.py --code 688248.SH --level 30分钟
    python examples/step11_same_level_demo.py --chart 5min                    # 对照：5 分钟K线图各画线段（旧做法）
    python examples/step11_same_level_demo.py --zoom 6000:9800                # 局部放大的原始K线范围
    python examples/step11_same_level_demo.py --stats docs/data/step11_units.csv --trades docs/data/step11_trades.csv
                                                                              # 用 stats_step11.py 的结果画统计图

做三件事：
    1. 逐根喂K线（ChanConfig(same_level=True)），打印同级别分解：每段的线段范围、中枢、为什么在那里结束、当下结束过几次、
       被推翻过几次；与 Step 6 的标准分解对照（段数、趋势）；
    2. 静态图 docs/img/step11_<代码>_<周期>_units.png：
         上 = 全部数据：K线 + 线段 + 同级别的走势类型（半透明粗线：上涨红、下跌青、盘整灰）+ 其中的中枢；下面两条色带：
              同级别分解与标准分解（Step 6）——同一段走势，两种分解规则；
         下 = 局部放大（默认第一段趋势附近）：中枢 A、B（虚线 GG / DD），比较力度的进入段 b、离开段 c、回头 r，
              当下暂时结束、后来被越过而推翻的结束点（橙色空心圈）；
    3. --stats：docs/img/step11_stats.png——各级别各种结束原因出现的次数与后来被推翻的比例；各程式每笔对随机入场。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop import ChanAnalyzer, ChanConfig  # noqa: E402
from chanlun_oop.core.same_level import SLReason, WAITING_TEXT  # noqa: E402
from chanlun_oop.core.trend import TrendKind  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402
from chanlun_oop.viz.style import LIGHT as C, setup_matplotlib  # noqa: E402

OUT = os.path.join(PROJECT, 'docs', 'img')
KIND = {'上涨': TrendKind.UP, '下跌': TrendKind.DOWN, '盘整': TrendKind.RANGE}


class _Band:
    """把 SLUnit 包成 ChanChart.add_trend_band 认识的样子（kind 用 TrendKind，status.value 用 open / ended / confirmed）。"""

    def __init__(self, u):
        self.start, self.end, self.kind, self.status = u.start, u.end, KIND[u.kind], u.status


def analyze(df, code, freq, upto=None):
    an = ChanAnalyzer(ChanConfig(same_level=True), symbol=code, freq=freq)
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an


def analyze_level(df, code, level, upto=None):
    """递归路线：1 分钟K线喂给 RecursiveAnalyzer，level 这一级打开同级别分解；返回那一级的视图（接口同 ChanAnalyzer）。"""
    from chanlun_oop.recursive import RecursiveAnalyzer
    ra = RecursiveAnalyzer(ChanConfig(), code, depth=4, configs={level: ChanConfig(same_level=True)})
    ra.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return ra[level]


def overturned_ends(u, keep_same=False):
    """这一段当下出现过、后来被推翻的结束：[(处理到第几根K线, 结束的线段, 原因)]。keep_same=False 时不含后来又回到
    同一个终点的（线段改了，推翻它的那段不见了）——统计时算（当下确实被推翻过，同 stats_step11.py），画图时不画。"""
    H = list(u.history)
    if u.spec.end is None:
        return H
    H = H[:-1]
    return H if keep_same else [h for h in H if h[1] != u.spec.end]


def report(an):
    tr = an.same_level_tracker
    U, S = tr.units, an.segments
    done = [u for u in U if u.spec.end is not None]
    print('%s %s：%d 根K线，%d 段次级别走势 → 同级别（%s）的走势类型 %d 段（趋势 %d、三段的 %d），开头 %d 段没有分进去' % (
        an.symbol, an.freq, len(an.raw_bars), len(S), tr.level, len(done), sum(1 for u in done if u.is_trend),
        sum(1 for u in done if u.segment_count == 3), tr.prefix))
    D = an.decomposition()
    print('对照 Step 6 的标准分解：%d 段（趋势 %d）' % (len(D), sum(1 for x in D if getattr(x, 'is_trend', False))))
    ends = sum(len(u.history) for u in U)
    over = sum(len(overturned_ends(u, True)) for u in U)
    print('当下的结束 %d 次，后来被推翻 %d 次（%.0f%%）；确认后又变 %d 次\n' % (
        ends, over, 100.0 * over / max(1, ends), tr.counts.get('violations', 0)))
    for u in U:
        print('  ' + u.explain())
        for at, e, r in overturned_ends(u, True):
            print('      · 第 %d 根K线时曾在线段 #%s 结束（%s），后来被推翻%s' % (
                at, e, SLReason(r).label if r else '', '（线段改了以后又回到这里结束）' if e == u.spec.end else ''))
    last = U[-1] if U else None
    if last is not None and last.spec.end is None:
        print('\n当下：%s 还在进行，%s' % (last.label(), WAITING_TEXT.get(last.spec.waiting, last.spec.waiting or '')))


def focus_unit(an):
    """局部放大看哪一段：第一段趋势；没有趋势就推翻次数最多的一段。"""
    U = an.same_level_units
    if not U:
        return None
    k = next((i for i, u in enumerate(U) if u.is_trend and u.spec.end is not None), None)
    if k is None:
        k = max(range(len(U)), key=lambda i: (len(overturned_ends(U[i])), -i))
    return k


def zoom_window(an, k):
    """局部放大的窗口：第 k 段与前后各一段。"""
    U = an.same_level_units
    if k is None:
        return 0, len(an.raw_bars) - 1
    a, b = U[max(0, k - 1)], U[min(len(U) - 1, k + 1)]
    hi = b.end.raw_index
    S, sp = an.segments, U[k].spec
    for j in (sp.leave, sp.back):                         # 离开段、回头可能在这段的终点之后（终点挪到了高点）
        if j is not None and j < len(S):
            hi = max(hi, S[j].end.raw_index)
    return max(0, a.start.raw_index - 40), min(len(an.raw_bars) - 1, hi + 60)


def fix_ylim(ax, an, a, b, lo_pad=0.10, hi_pad=0.16):
    bars = an.raw_bars[a:b + 1]
    lo, hi = min(x.low for x in bars), max(x.high for x in bars)
    sp = hi - lo or 1
    ax.set_ylim(lo - sp * lo_pad, hi + sp * hi_pad)


def draw_units(ax, c, an, a, b, detail=False, fs=8.5, focus=None):
    """同级别的走势类型：起点到终点一道粗线；其中的中枢（蓝框；detail 时加 GG / DD 虚线、A B 字母）；分界点黑点；
    detail 时再标被推翻过的结束点（橙色空心圈），以及 focus 那一段的进入段 b、离开段 c、回头 r。"""
    from matplotlib.patches import Rectangle
    S, U = an.segments, an.same_level_units
    lo, hi = ax.get_ylim()
    bg = dict(facecolor=C['surface'], edgecolor='none', pad=0.5, alpha=0.85)
    col_p = C['accent']
    for u in U:
        x0, x1 = u.start.raw_index, u.end.raw_index
        if x1 < a or x0 > b:
            continue
        col = c.trend_color(KIND[u.kind])
        ls = '-' if u.is_confirmed else ((0, (5, 3)) if u.spec.end is not None else (0, (1.2, 2.4)))
        ax.plot([x0, x1], [u.start.price, u.end.price], color=col, lw=9 if detail else 6.5,
                alpha=0.36 if u.is_trend else 0.30, ls=ls, solid_capstyle='round', zorder=4.6)
        nz = [p for p in u.pivots if not p.minimal]
        for p in u.pivots:
            if p.minimal and not detail:
                continue
            px0, px1 = S[p.first].start.raw_index, S[min(p.last, len(S) - 1)].end.raw_index
            ax.add_patch(Rectangle((px0, p.zd), px1 - px0, max(p.zg - p.zd, (hi - lo) * 0.002), facecolor=col_p,
                                   alpha=0.14, edgecolor=col_p, lw=1.4, zorder=5))
            if detail and not p.minimal:
                for v in (p.dd, p.gg):
                    ax.plot([px0, px1], [v, v], color=col_p, lw=0.9, ls=(0, (2, 2)), zorder=5)
                if len(nz) > 1 or u.is_trend:
                    ax.annotate('ABCDEFGH'[nz.index(p)], ((px0 + px1) / 2.0, p.gg), xytext=(0, 4),
                                textcoords='offset points', ha='center', va='bottom', fontsize=fs + 3, color=col_p,
                                fontweight='bold', zorder=11)
        if detail and u.spec.other is not None:
            q = u.spec.other
            qx0, qx1 = S[q.first].start.raw_index, S[min(q.last, len(S) - 1)].end.raw_index
            ax.add_patch(Rectangle((qx0, q.zd), qx1 - qx0, q.zg - q.zd, facecolor=C['accent2'], alpha=0.10,
                                   edgecolor=C['accent2'], lw=1.3, ls=(0, (5, 3)), zorder=5))
        if detail or u.is_trend:
            xm, ym = (x0 + x1) / 2.0, (u.start.price + u.end.price) / 2.0
            txt = '%s%s' % (u.label(), ' · ' + u.reason.label if u.reason is not None else ' · 进行中')
            up = u.spec.direction > 0
            ax.annotate(txt, (xm, ym), xytext=(0, -14 if up else 14), textcoords='offset points', ha='center',
                        va='center', fontsize=fs, color=col if u.kind != '盘整' else C['ink2'], fontweight='bold',
                        zorder=11, bbox=bg)
        if detail:
            sp = u.spec
            for k, nm, cc in ((sp.enter, 'b', C['violet']), (sp.leave, 'c', C['accent2']), (sp.back, 'r', col_p)):
                if u.index != focus or k is None or k >= len(S):
                    continue
                g = S[k]
                if g.end.raw_index < a or g.start.raw_index > b:
                    continue
                ax.plot([g.start.raw_index, g.end.raw_index], [g.start.price, g.end.price], color=cc, lw=8, alpha=0.32,
                        solid_capstyle='round', zorder=4.8)
                ax.annotate(nm, ((g.start.raw_index + g.end.raw_index) / 2.0, (g.start.price + g.end.price) / 2.0),
                            xytext=(-9, 0), textcoords='offset points', ha='right', va='center', fontsize=fs + 3,
                            color=cc, fontweight='bold', fontstyle='italic', zorder=11)
            for at, e, r in overturned_ends(u):
                if e is None or e >= len(S):
                    continue
                pt = S[e].end
                if a <= pt.raw_index <= b:
                    ax.plot([pt.raw_index], [pt.price], marker='o', markersize=13, markerfacecolor='none',
                            markeredgecolor=C['accent2'], markeredgewidth=2.0, zorder=10)
    shown = [u for u in U if u.end.raw_index >= a and u.start.raw_index <= b]
    pts = ([shown[0].start] + [u.end for u in shown if u.spec.end is not None]) if shown else []
    for p in pts:
        if a <= p.raw_index <= b:
            ax.plot([p.raw_index], [p.price], marker='o', markersize=5.5, color=C['ink'], zorder=10.5)


def legend_items(c, detail=False):
    items = [('上涨', dict(color=C['up'], lw=7, alpha=0.4)), ('下跌', dict(color=C['down'], lw=7, alpha=0.4)),
             ('盘整（实线已确认 / 虚线已结束 / 点线进行中）', dict(color=C['muted'], lw=7, alpha=0.35)),
             ('中枢（不延伸，恰好三段）', dict(color=C['accent'], lw=6, alpha=0.3)),
             ('分界点', dict(color=C['ink'], marker='o', ls='none', markersize=5.5))]
    if detail:
        items += [('b 进入段', dict(color=C['violet'], lw=7, alpha=0.35)), ('c 离开段', dict(color=C['accent2'], lw=7, alpha=0.35)),
                  ('被推翻的结束点', dict(color=C['accent2'], marker='o', ls='none', markersize=9, markerfacecolor='none',
                                   markeredgewidth=2.0))]
    return items


def figure_units(an, out_dir, tag, zoom=None):
    S, U = an.segments, an.same_level_units
    tr = an.same_level_tracker
    end = len(an.raw_bars) - 1
    done = [u for u in U if u.spec.end is not None]
    ends = sum(len(u.history) for u in U)
    over = sum(len(overturned_ends(u, True)) for u in U)
    uw = '次级别走势' if hasattr(an, 'move_builder') else '线段'     # 递归出的级别：单位是下一级走势类型的连接
    c = ChanChart(an.raw_bars, 0, end, freq=an.freq, rows=2, height=13.2, height_ratios=[1, 1.15],
                  title=('%s %s  同级别分解：%d 段' + uw + ' → %s同级别的走势类型 %d 段（趋势 %d、三段的 %d）；当下的结束 %d 次，'
                         '后来被推翻 %d 次（%.0f%%）') % (
                            an.symbol, an.freq, len(S), tr.level, len(done), sum(1 for u in done if u.is_trend),
                            sum(1 for u in done if u.segment_count == 3), ends, over, 100.0 * over / max(1, ends)))
    head = ('全部数据（1 分钟K线）：粗黑线 = %s，' % uw) if uw != '线段' else '全部数据：粗黑线 = 线段，'
    ax = c.new_axes(head + '半透明粗线 = 同级别的走势类型，蓝框 = 其中的中枢（只画不是"三段"的）；'
                    '下面两条色带：同级别分解（L38 第3段：允许盘整+盘整）与标准分解（Step 6：盘整+盘整合成扩张）')
    c.draw_raw(ax)
    fix_ylim(ax, an, 0, end, hi_pad=0.22)
    c.draw_segments_raw(ax, S, mark_case=False, mark_start=False, lw_scale=0.45, alpha=0.7)
    draw_units(ax, c, an, 0, end, fs=7.8)
    c.legend(ax, legend_items(c), loc='upper left', ncol=5, handlelength=2.6)
    c.add_trend_band(ax, [_Band(u) for u in U], label='同级别分解', size='4%')
    c.add_trend_band(ax, an.decomposition(), label='标准分解（Step 6）', size='4%', pad=0.04)
    k = focus_unit(an)
    a, b = zoom or zoom_window(an, k)
    c.start, c.end = a, b
    ax2 = c.new_axes('局部放大（原始K线 #%d–#%d）：A、B = 中枢（虚线 GG / DD），%s的 b = 进入段，c = 离开段，r = 回头；'
                     '橙色空心圈 = 当下暂时结束、后来被越过而推翻的结束点（L42 答疑16）' % (
                         a, b, U[k].label() if k is not None else ''))
    c.draw_raw(ax2)
    fix_ylim(ax2, an, a, b, hi_pad=0.2)
    c.draw_segments_raw(ax2, [s for s in S if s.end.raw_index >= a and s.start.raw_index <= b], mark_case=False,
                        mark_start=False, fs=9)
    draw_units(ax2, c, an, a, b, detail=True, fs=8.8, focus=k)
    c.legend(ax2, legend_items(c, True), loc='upper left', ncol=4, handlelength=2.6)
    return c.save(os.path.join(out_dir, '%s_units.png' % tag))


# ============================================================================ 统计图
def draw_stats(units_csv, trades_csv, path):
    """左：各级别每种结束原因当下出现的次数（浅色）与其中后来被推翻的（深色）；右：各程式每笔平均收益对随机入场。"""
    import pandas as pd
    plt = setup_matplotlib()
    u = pd.read_csv(units_csv)
    t = pd.read_csv(trades_csv) if trades_csv else None
    reasons = [r for r in SLReason]
    levels = [lv for lv in ('1分钟', '5分钟', '30分钟', '1min', '5min', '30min') if lv in set(u['level'])]
    fig = plt.figure(figsize=(16.5, 3.1 * len(levels) + 1.8), facecolor=C['surface'])
    gs = fig.add_gridspec(len(levels), 2, width_ratios=[1.15, 1], hspace=0.62, wspace=0.30, left=0.10, right=0.97,
                          top=0.86, bottom=0.07)
    order = ['SL', 'L38', 'L39s', 'L39']
    for row, lv in enumerate(levels):
        g = u[u['level'] == lv].sum(numeric_only=True)
        ax = fig.add_subplot(gs[row, 0])
        ys = list(range(len(reasons)))[::-1]
        top = max(g['n_' + r.value] for r in reasons) or 1
        for y, r in zip(ys, reasons):
            n, v = g['n_' + r.value], g['v_' + r.value]
            ax.barh([y], [n], height=0.62, color=C['accent'], alpha=0.25, zorder=2)
            ax.barh([y], [v], height=0.62, color=C['accent'], zorder=3)
            ax.text(n + top * 0.015, y, '%d 次，推翻 %d（%.0f%%）' % (n, v, 100.0 * v / max(1, n)), fontsize=8.4,
                    color=C['ink2'], va='center')
        ax.set_yticks(ys)
        ax.set_yticklabels([r.label for r in reasons], fontsize=9, color=C['ink'])
        ax.set_xlim(0, top * 1.45)
        ax.set_ylim(-0.7, len(reasons) - 0.3)
        ax.grid(axis='x', color=C['grid'], lw=0.8, zorder=0)
        ax.tick_params(axis='x', labelsize=8.2, colors=C['ink2'])
        ax.tick_params(axis='y', length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title('%s：%d 段线段 → %d 段走势类型（趋势 %d），当下的结束 %d 次、被推翻 %d 次（%.0f%%）' % (
            lv, g['segments'], g['units'], g['trends'], g['ends'], g['revised'], 100.0 * g['revised'] / max(1, g['ends'])),
            loc='left', fontsize=10, color=C['ink'], pad=6)
        if t is None:
            continue
        ax2 = fig.add_subplot(gs[row, 1])
        rows = []
        for name, d in t[t['strategy'].str.endswith('@' + lv)].groupby('strategy'):
            e = name.split('@')[0]
            if e in order and len(d):
                rows.append((name, e, len(d), d['ret'].mean() * 100, d['rand'].mean() * 100, (d['rank'] > 0.5).mean(),
                             (d['exit_last'] == 'RV').mean()))
        rows.sort(key=lambda r: order.index(r[1]))
        if not rows:
            ax2.set_axis_off()
            continue
        ys2 = list(range(len(rows)))[::-1]
        lo = min(min(r[3], r[4]) for r in rows)
        hi = max(max(r[3], r[4]) for r in rows)
        span = (hi - lo) or 1.0
        for y, r in zip(ys2, rows):
            name, e, n, mr, rr, beat, rv = r
            ax2.plot([rr, mr], [y, y], color=C['axis'], lw=1.6, zorder=1)
            ax2.plot([rr], [y], marker='o', markersize=8, markerfacecolor=C['surface'], markeredgecolor=C['muted'],
                     markeredgewidth=1.6, zorder=3)
            ax2.plot([mr], [y], marker='o', markersize=8, color=C['accent'], markeredgecolor=C['surface'],
                     markeredgewidth=1.2, zorder=4)
            ax2.text(max(mr, rr) + span * 0.05, y, '%d 笔 · 胜过随机 %.0f%%%s' % (
                n, beat * 100, ' · RV 出场 %.0f%%' % (rv * 100) if rv else ''), fontsize=8.3, color=C['ink2'], va='center')
        ax2.set_xlim(min(lo, 0) - span * 0.1, hi + span * 1.1)
        ax2.set_ylim(-0.7, len(rows) - 0.3)
        ax2.set_yticks(ys2)
        ax2.set_yticklabels([r[0] for r in rows], fontsize=9, color=C['ink'])
        ax2.axvline(0, color=C['axis'], lw=1.0)
        ax2.grid(axis='x', color=C['grid'], lw=0.8)
        ax2.tick_params(axis='x', labelsize=8.2, colors=C['ink2'])
        ax2.tick_params(axis='y', length=0)
        for sp in ax2.spines.values():
            sp.set_visible(False)
        ax2.set_title('%s 的程式：每笔平均收益（%%，扣费用与滑点）' % lv, loc='left', fontsize=10, color=C['ink'], pad=6)
    fig.legend(handles=[plt.Line2D([], [], color=C['accent'], lw=7, alpha=0.25, label='当下出现的结束'),
                        plt.Line2D([], [], color=C['accent'], lw=7, label='其中后来被推翻的'),
                        plt.Line2D([], [], marker='o', ls='', markersize=8, color=C['accent'], label='程式的交易'),
                        plt.Line2D([], [], marker='o', ls='', markersize=8, markerfacecolor=C['surface'],
                                   markeredgecolor=C['muted'], label='随机入场（同样的持有根数，每笔 400 次）')],
               loc='upper left', bbox_to_anchor=(0.10, 0.935), ncol=4, fontsize=9, frameon=False)
    fig.suptitle('Step 11：26 只股票的同级别分解（1 分钟数据，1 / 5 / 30 分钟联立）；SL / L39s 以线段为单位，'
                 'L38 / L39 以同级别分解的走势类型为单位', x=0.01, ha='left', fontsize=12.5, color=C['ink'],
                 fontweight='bold')
    fig.savefig(path, dpi=150, facecolor=C['surface'])
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='300308.SZ')
    ap.add_argument('--level', default='5分钟', help='递归出的哪一级做同级别分解（默认 5分钟）')
    ap.add_argument('--chart', default='', help='对照：不用递归，直接在这个周期的K线图上画线段（例如 5min）')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根原始K线（模拟当下），默认全部')
    ap.add_argument('--zoom', default='', help='局部放大的原始K线序号范围，如 6000:9800（默认第一段趋势附近）')
    ap.add_argument('--img', default=OUT)
    ap.add_argument('--stats', default='', help='stats_step11.py 写的分解表（--units 的 CSV）：画统计图')
    ap.add_argument('--trades', default='', help='stats_step11.py 写的交易表（CSV），与 --stats 一起用')
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()
    os.makedirs(a.img, exist_ok=True)
    if a.stats:
        print(draw_stats(a.stats, a.trades, os.path.join(a.img, 'step11_stats.png')))
        return
    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    if a.chart:
        an = analyze(src.get_bars(a.code, a.chart), a.code, a.chart, a.upto)
        tag = 'step11_%s_%s' % (a.code.replace('.', ''), a.chart)
    else:
        an = analyze_level(src.get_bars(a.code, '1min'), a.code, a.level, a.upto)
        tag = 'step11_%s_%s' % (a.code.replace('.', ''), a.level.replace('分钟', 'min').replace('日线', 'D'))
    report(an)
    zoom = tuple(int(x) for x in a.zoom.split(':')) if a.zoom else None
    print('\n静态图：', figure_units(an, a.img, tag, zoom))
    if a.replay:
        from build_replay import build as build_replay
        print('回放页面：', build_replay(code=a.code, source=a.source) + '#step11')


if __name__ == '__main__':
    main()
