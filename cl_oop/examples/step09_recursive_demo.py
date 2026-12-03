# -*- coding: utf-8 -*-
"""
Step 9 演示：只在 1 分钟K线上画线段，往上递归出 5 分钟、30 分钟、日线级别（L63 第5段、L35 第4段、L33 第2段）。

    python examples/step09_recursive_demo.py                       # 默认 300308.SZ：打印各级，画两张图
    python examples/step09_recursive_demo.py --code 301377.SZ --zoom 2026-01-08
    python examples/step09_recursive_demo.py --stats docs/data/step09_stats.csv   # 26 只股票的统计图

做三件事：
    1. RecursiveAnalyzer 逐根喂完 1 分钟数据，打印各级：次级别走势（含 3+3+3 分组的）、中枢、走势类型、当下的区间套；
    2. docs/img/step09_<代码>_levels.png：全部数据只有一张图（1 分钟K线，按列并起来画），1 分钟的线段（细灰）、5 分钟级别的
       次级别走势（蓝，= 1 分钟走势类型的连接）、30 分钟级别（橙）、日线级别（紫）与各级中枢；下面三栏是各级比较力度用的
       MACD（5 分钟、30 分钟、日线，L63 第6段），都在 1 分钟K线上分组计算；
    3. docs/img/step09_<代码>_split.png：一个 9 段的 1 分钟中枢按 3+3+3 拆成三个 1 分钟走势，三者重叠成 5 分钟中枢（L33 第2段、
       2007-07-31 答疑7）——左边是 1 分钟线段与中枢，右边是递归出的 5 分钟级别；
       --zoom 日期：另画那天前后的区间套（各级 c 的终点是同一个极值，L27 第5段）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop.data import LocalCsvSource  # noqa: E402
from chanlun_oop.recursive import RecursiveAnalyzer  # noqa: E402
from chanlun_oop.viz.style import LIGHT as C, setup_matplotlib  # noqa: E402

OUT = os.path.join(PROJECT, 'docs', 'img')
LV = ['#52514e', C['accent'], C['accent2'], '#8e2bb0']      # 线段、5 分钟、30 分钟、日线级别（同回放页 --lv0..3）
LW = [0.7, 1.7, 2.6, 3.4]


def describe(ra):
    print(repr(ra))
    for n in ra.freqs:
        lv = ra[n]
        M, P, T = lv.segments, lv.pivots, lv.trend_types
        sp = sum(1 for m in M if getattr(m, 'split', False))
        print('  %s：次级别走势 %d 段（3+3+3 %d），中枢 %d 个（9 段 %d），走势类型 %d 段（趋势 %d），MACD %s' % (
            n, len(M), sp, len(P), sum(1 for p in P if p.upgraded), len(T), sum(1 for t in T if t.is_trend),
            lv.div_macd.label))
    print(ra.describe_now())


def columns(bars, x0, x1, n=1400):
    per = max(1, (x1 - x0 + 1) // n)
    out = []
    for k in range(x0, x1 + 1, per):
        g = bars[k:min(x1 + 1, k + per)]
        out.append((k, k + len(g) - 1, max(b.high for b in g), min(b.low for b in g)))
    return out, per


def draw_price(ax, ra, x0, x1, levels=(0, 1, 2, 3), pivot_levels=(1, 2, 3), labels=True):
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Rectangle
    bars = ra.raw_bars
    cols, per = columns(bars, x0, x1)
    ax.add_collection(LineCollection([[((a + b) / 2, l), ((a + b) / 2, h)] for a, b, h, l in cols], colors=C['raw'],
                                     linewidths=0.9 if per > 1 else 1.0, zorder=1))
    F = ra.freqs
    for li in pivot_levels:
        if li >= len(F):
            continue
        for p in ra[F[li]].pivots:
            a, b = p.start.raw_index, p.end.raw_index
            if b < x0 or a > x1:
                continue
            ax.add_patch(Rectangle((a, p.zd), b - a, p.zg - p.zd, facecolor=LV[li], alpha=0.09, edgecolor=LV[li],
                                   lw=0.8 + 0.5 * li, zorder=2, ls='-' if p.is_confirmed else (0, (4, 2))))
            if labels and li >= 1 and a >= x0:
                ax.text(a, p.zg, ' %s #%d%s' % (F[li], p.index, ' · 9 段' if p.upgraded else ''), fontsize=7.6,
                        color=LV[li], va='bottom', ha='left', zorder=6, fontweight='bold')
    for li in levels:
        if li >= len(F):
            continue
        for m in ra[F[li]].segments:
            if m.end.raw_index < x0 or m.start.raw_index > x1:
                continue
            ax.plot([m.start.raw_index, m.end.raw_index], [m.start.price, m.end.price], color=LV[li], lw=LW[li],
                    alpha=0.85 if li else 0.6, zorder=3 + li, solid_capstyle='round',
                    ls='-' if m.is_confirmed or li == 0 else (0, (5, 3)))
    lo = min(c[3] for c in cols)
    hi = max(c[2] for c in cols)
    ax.set_xlim(x0, x1)
    ax.set_ylim(lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.08)
    return per


def style(ax, bars, x0, x1, n=9, xlabels=True):
    ax.set_facecolor(C['surface'])
    for sp in ax.spines.values():
        sp.set_color(C['axis'])
    ax.grid(axis='y', color=C['grid'], lw=0.7)
    ax.tick_params(labelsize=8.2, colors=C['ink2'])
    ticks = list(range(x0, x1 + 1, max(1, (x1 - x0) // n)))
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(bars[k].time)[:10] if xlabels else '' for k in ticks], fontsize=8.2, color=C['ink2'])


def draw_macd(ax, lv, x0, x1, name):
    m = lv.div_macd
    rows = [r for r in m.series() if r[1] >= x0 and r[0] <= x1]
    for a, b, d, e, h in rows:
        ax.bar((a + b) / 2, h, width=max(1, b - a + 1) * 0.8, color=C['up'] if h > 0 else C['down'], alpha=0.75,
               lw=0)
    xs = [(a + b) / 2 for a, b, *_ in rows]
    ax.plot(xs, [r[2] for r in rows], color=C['ink'], lw=0.9)
    ax.plot(xs, [r[3] for r in rows], color='#b88600', lw=0.9)
    ax.axhline(0, color=C['axis'], lw=0.8)
    ax.set_xlim(x0, x1)
    ax.text(0.003, 0.93, '%s级别比较力度用的 %s（L63 第6段：看大级别的 MACD 图，不用把太多柱子相加；在 1 分钟K线上按交易时段分组算）' % (
        name, m.label), transform=ax.transAxes, fontsize=8.4, color=C['ink'], va='top')


def draw_levels(ra, path, x0=0, x1=None):
    plt = setup_matplotlib()
    bars = ra.raw_bars
    x1 = len(bars) - 1 if x1 is None else x1
    F = ra.freqs
    up = [li for li in range(1, len(F)) if ra[F[li]].segments]
    fig = plt.figure(figsize=(16, 9.6 + 1.3 * len(up)), facecolor=C['surface'])
    gs = fig.add_gridspec(1 + len(up), 1, height_ratios=[4.2] + [1] * len(up), hspace=0.16, left=0.05, right=0.985,
                          top=0.92, bottom=0.04)
    ax = fig.add_subplot(gs[0])
    per = draw_price(ax, ra, x0, x1)
    style(ax, bars, x0, x1)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    hs = [Line2D([], [], color=LV[0], lw=LW[0] + 0.4, label='线段（1 分钟级别的次级别走势）')]
    for li in range(1, len(F)):
        hs.append(Line2D([], [], color=LV[li], lw=LW[li], label='%s级别的次级别走势（%s走势类型的连接）' % (F[li], F[li - 1])))
    for li in range(1, len(F)):
        if ra[F[li]].pivots:
            hs.append(Patch(facecolor=LV[li], alpha=0.25, edgecolor=LV[li], label='%s中枢' % F[li]))
    ax.legend(handles=hs, loc='upper left', fontsize=8.2, frameon=False, ncol=2)
    s = ra.summary()
    txt = '；'.join('%s 中枢 %d' % (n, len(ra[n].pivots)) for n in F)
    ax.set_title('%s：只在 1 分钟K线上画分型、笔、线段，往上全靠中枢与走势类型的递归（L63 第5段、L35 第4段、2007-07-11 答疑7）\n'
                 '%d 根 1 分钟K线（每根竖线 = %d 根），%s → %s；%s；实线 = 已确认，虚线 = 已结束 / 进行中' % (
                     ra.symbol, s['bars'], per, str(bars[x0].time)[:10], str(bars[x1].time)[:10], txt),
                 loc='left', fontsize=10.6, color=C['ink'], pad=8, linespacing=1.5)
    for k, li in enumerate(up):
        a2 = fig.add_subplot(gs[1 + k], sharex=ax)
        draw_macd(a2, ra[F[li]], x0, x1, F[li])
        style(a2, bars, x0, x1, xlabels=k == len(up) - 1)
    fig.savefig(path, dpi=140, facecolor=C['surface'])
    plt.close(fig)
    return path


def find_split(ra, prefer=None):
    """一个前三段都来自同一个 9 段 1 分钟中枢（3+3+3）的 5 分钟中枢：(5 分钟中枢, 1 分钟中枢)。"""
    lv = ra['5分钟']
    best = None
    for p in lv.pivots:
        ms = lv.segments[p.first:p.first + 3]
        if len(ms) == 3 and all(m.split for m in ms) and all(len(m.units) == 1 for m in ms) \
                and ms[0].units[0] is ms[1].units[0] is ms[2].units[0]:
            P1 = ms[0].units[0].pivots[0]
            if best is None or (prefer is not None and P1.done < best[1].done):
                best = (p, P1)
            if prefer is None:
                break
    return best


def draw_split(ra, path):
    plt = setup_matplotlib()
    from matplotlib.patches import Rectangle
    got = find_split(ra, prefer='small')
    if got is None:
        print('没有找到 3+3+3 的例子')
        return None
    p5, p1 = got
    lv = ra['5分钟']
    bars = ra.raw_bars
    segs = ra['1分钟'].segments
    a = segs[max(0, p1.first - 2)].start.raw_index
    b = segs[min(len(segs) - 1, p1.first + p1.count + 2)].end.raw_index
    fig, axes = plt.subplots(1, 2, figsize=(16, 6.6), facecolor=C['surface'], sharey=True,
                             gridspec_kw=dict(wspace=0.04, left=0.05, right=0.985, top=0.83, bottom=0.08))
    for k, ax in enumerate(axes):
        draw_price(ax, ra, a, b, levels=(0,) if k == 0 else (0, 1), pivot_levels=(), labels=False)
        style(ax, bars, a, b, n=5)
    ax = axes[0]
    ax.add_patch(Rectangle((p1.start.raw_index, p1.zd), p1.end.raw_index - p1.start.raw_index, p1.zg - p1.zd,
                           facecolor=LV[0], alpha=0.10, edgecolor=LV[0], lw=1.2, zorder=2))
    sw = [m for m in p1.swings if not m.is_open][:9]
    for g in range(3):
        grp = sw[3 * g:3 * g + 3]
        x0, x1 = grp[0].start.raw_index, grp[-1].end.raw_index
        lo, hi = min(m.low for m in grp), max(m.high for m in grp)
        ax.add_patch(Rectangle((x0, lo), x1 - x0, hi - lo, fill=False, edgecolor=LV[1], lw=1.4, ls=(0, (4, 2)), zorder=4))
        ax.text((x0 + x1) / 2, hi, '第 %d 组（3 段）' % (g + 1), fontsize=8.6, color=LV[1], ha='center', va='bottom')
    ax.set_title('1 分钟：线段构成的中枢 #%d [%s, %s]，震荡 %d 段（≥ 9 段）\nL33 第2段："一旦出现6段的延伸，加上形成中枢本身的那三段，'
                 '就构成更大级别的中枢了"' % (p1.index, p1.zd, p1.zg, p1.done), loc='left', fontsize=10, color=C['ink'],
                 linespacing=1.5)
    ax = axes[1]
    ax.add_patch(Rectangle((p5.start.raw_index, p5.zd), p5.end.raw_index - p5.start.raw_index, p5.zg - p5.zd,
                           facecolor=LV[1], alpha=0.12, edgecolor=LV[1], lw=1.8, zorder=2))
    z = p1.upgrade_zone()
    ax.set_title('递归出的 5 分钟级别：三组各是一个 1 分钟走势，三段重叠 → 5 分钟中枢 #%d [%s, %s]\n'
                 '= 3+3+3 的区间 %s（2007-07-31 答疑7："按3+3+3这样组合后确定5分钟的"）' % (
                     p5.index, p5.zd, p5.zg, '[%s, %s]' % z if z else '—'), loc='left', fontsize=10, color=C['ink'],
                 linespacing=1.5)
    fig.suptitle('%s：9 段的 1 分钟中枢按 3+3+3 拆成三个本级别的走势（L43 第11段：一个本级别的走势类型里不能有更大级别的中枢）'
                 % ra.symbol, x=0.01, ha='left', fontsize=11.5, color=C['ink'], fontweight='bold')
    fig.savefig(path, dpi=140, facecolor=C['surface'])
    plt.close(fig)
    return path


def draw_stats(stats_csv, chains_csv, path):
    import pandas as pd
    plt = setup_matplotlib()
    s = pd.read_csv(stats_csv)
    c = pd.read_csv(chains_csv) if chains_csv and os.path.exists(chains_csv) else None
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.8), facecolor=C['surface'],
                             gridspec_kw=dict(wspace=0.32, left=0.05, right=0.985, top=0.8, bottom=0.12))
    ax = axes[0]
    names = ['1分钟', '5分钟', '30分钟', '日线']
    tags = ['L1', 'L2', 'L3', 'L4']
    piv = [s[t + '_pivots'].sum() for t in tags]
    spl = [s.get(t + '_from_split', pd.Series([0])).sum() for t in tags]
    xs = range(len(names))
    ax.bar(xs, piv, color=[LV[0], LV[1], LV[2], LV[3]], alpha=0.85, width=0.6)
    ax.bar(xs, spl, color=C['surface'], alpha=0.55, width=0.6, hatch='///', edgecolor=C['ink2'], lw=0)
    for x, v, w in zip(xs, piv, spl):
        ax.text(x, v, '%d%s' % (v, '（3+3+3 %d）' % w if w else ''), ha='center', va='bottom', fontsize=8.6, color=C['ink'])
    ax.set_yscale('log')
    ax.set_xticks(list(xs))
    ax.set_xticklabels(names, fontsize=9)
    ax.set_title('各级的中枢（26 只股票合计，对数轴）\n斜纹 = 前三段都来自同一个 9 段中枢（L33 第2段）', loc='left', fontsize=10,
                 color=C['ink'], linespacing=1.5)
    ax = axes[1]
    reach = s['top'].value_counts()
    ax.barh([0, 1], [reach.get('30分钟', 0), reach.get('日线', 0)], color=[LV[2], LV[3]], height=0.5)
    for y, v in zip([0, 1], [reach.get('30分钟', 0), reach.get('日线', 0)]):
        ax.text(v + 0.2, y, '%d 只' % v, va='center', fontsize=9, color=C['ink'])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(['到 30 分钟级别', '到日线级别'], fontsize=9)
    m5, m30 = s['M5_pivots'].sum(), s['M30_pivots'].sum()
    ax.set_title('一年半的 1 分钟数据能递归到哪一级（有中枢的最高一级）\n对照：5 分钟K线各画线段的中枢 %d、30 分钟K线 %d；'
                 '递归的 %d、%d' % (m5, m30, s['L2_pivots'].sum(), s['L3_pivots'].sum()), loc='left', fontsize=10,
                 color=C['ink'], linespacing=1.5)
    ax.set_xlim(0, max(reach.max() * 1.3, 1))
    ax = axes[2]
    if c is not None and len(c):
        lv_names = [n for n in ('5分钟', '30分钟') if (c['level'] == n).any()]
        top = max(len(c[c['level'] == n]) for n in lv_names)
        for k, n in enumerate(lv_names):
            g = c[c['level'] == n]
            cnt = g['depth'].value_counts().sort_index()
            left = 0
            for d, v in cnt.items():
                ax.barh(k, v, left=left, color=LV[min(3, int(d))], alpha=0.25 + 0.25 * d, height=0.5, edgecolor=C['surface'])
                if v > top * 0.12:
                    ax.text(left + v / 2, k, '%d 级\n%d' % (d, v), ha='center', va='center', fontsize=8.4, color=C['ink'])
                left += v
            ax.text(left + top * 0.02, k, '、'.join('%d 级 %d' % (d, v) for d, v in cnt.items()), va='center',
                    fontsize=8.4, color=C['ink2'])
        ax.set_xlim(0, top * 1.45)
        ax.set_yticks(range(len(lv_names)))
        ax.set_yticklabels(['%s级别' % n for n in lv_names], fontsize=9)
        ax.set_title('成立过的背驰点（第一类、盘整背驰点）往下：同一个极值上\n有几级都有背驰点（L35 第13段、L27 第5段）',
                     loc='left', fontsize=10, color=C['ink'], linespacing=1.5)
    for ax in axes:
        ax.set_facecolor(C['surface'])
        for sp in ax.spines.values():
            sp.set_color(C['axis'])
        ax.tick_params(labelsize=8.4, colors=C['ink2'])
    fig.suptitle('Step 9：26 只股票、2025-02 至 2026-10 的 1 分钟数据，只在 1 分钟K线上画线段，往上递归 4 级',
                 x=0.01, ha='left', fontsize=12.5, color=C['ink'], fontweight='bold')
    fig.savefig(path, dpi=140, facecolor=C['surface'])
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='300308.SZ')
    ap.add_argument('--depth', type=int, default=4)
    ap.add_argument('--stats', default='')
    ap.add_argument('--chains', default=os.path.join(PROJECT, 'docs', 'data', 'step09_chains.csv'))
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.stats:
        print(draw_stats(a.stats, a.chains, os.path.join(OUT, 'step09_stats.png')))
        return
    df = LocalCsvSource().get_bars(a.code, '1min')
    ra = RecursiveAnalyzer.from_dataframe(df, depth=a.depth, symbol=a.code)
    describe(ra)
    if a.list:
        return
    tag = a.code.replace('.', '')
    print(draw_levels(ra, os.path.join(OUT, 'step09_%s_levels.png' % tag)))
    print(draw_split(ra, os.path.join(OUT, 'step09_%s_split.png' % tag)))


if __name__ == '__main__':
    main()
