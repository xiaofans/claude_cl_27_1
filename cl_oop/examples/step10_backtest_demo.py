# -*- coding: utf-8 -*-
"""
Step 10 演示：独立的回测器跑原文的操作程式（1 分钟数据；级别由 Step 9 的递归得到：只在 1 分钟K线上画线段，
往上 5 分钟、30 分钟级别；第 k 根收盘下单、第 k+1 根开盘成交）。

    python examples/step10_backtest_demo.py                                  # 默认 300308.SZ：B3@5分钟 与对照
    python examples/step10_backtest_demo.py --code 688800.SH --strategy SL@1分钟 --others PB@1分钟,B3@5分钟 \
           --chart-from 2026-03-01 --chart-to 2026-05-31                       # 图只画这一段（权益仍是整段）
    python examples/step10_backtest_demo.py --route multi --strategy B3@5min  # 对照：多周期联立
    python examples/step10_backtest_demo.py --list                           # 只打印，不画图
    python examples/step10_backtest_demo.py --source long --warmup 120 --code 000012.SZ --strategy L25@30分钟 \
           --others B3@30分钟,L25-n@30分钟 --out docs/img/topic02_000012SZ.png      # 专题 2（长数据）
    python examples/step10_backtest_demo.py --stats docs/data/step10_trades.csv   # 用统计结果画 docs/img/step10_stats.png

做三件事：
    1. 跑一遍 Backtester：要看的程式（--strategy）、几个对照程式（--others）与买入持有，前 20 个交易日预热；
    2. 打印：各程式的结果（总收益、回撤、笔数、胜率、每笔、持仓占比），要看的程式每一笔交易的买卖时刻、价格、理由（引用原文）；
    3. 画 docs/img/step10_<代码>_<程式>.png：上面是 1 分钟K线（高低点，按列并起来画）、操作级别的次级别走势、中枢、
       每笔交易（▲ 买入、▼ 卖出、浅色带 = 持仓），
       下面是各程式的权益曲线与买入持有。线段、中枢是数据结束时的划分；交易当时用的是当时的结构（逐步重放见回放页 Step 10）。
--stats：读 stats_step10.py 写的交易表，画每笔平均收益对随机入场（同样的持有根数）的比较、入场价高出买点价位的中位数。
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop.backtest import Backtester, BuyAndHold, metrics_line  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.bt_player import make_strategy  # noqa: E402
from chanlun_oop.viz.style import LIGHT as C, setup_matplotlib  # noqa: E402

OUT = os.path.join(PROJECT, 'docs', 'img')
FREQS = ('1min', '5min', '30min')
SERIES = [C['accent'], C['violet'], C['accent2']]       # 已用 validate_palette.js 验过（浅色底）


def warmup_start(df, days=20):
    d = df['time'].dt.date
    first = d.drop_duplicates().tolist()
    return int((d >= first[days]).values.argmax()) if len(first) > days else 0


def slug(name):
    name = name.replace('分钟', 'min').replace('日线', 'D')
    return re.sub(r'[^0-9A-Za-z]+', '', name.replace('+x', 'x').replace('@', '_'))


# ============================================================================ 一只股票
def run_one(code, strategy, others, source='local', route='recursive', warmup=20):
    src = {'local': LocalCsvSource, 'long': LocalCsvSource.long, 'tushare': TushareSource}[source]()
    df = src.get_bars(code, FREQS[0])
    strats = [make_strategy(strategy)] + [make_strategy(o) for o in others if o != strategy] + [BuyAndHold()]
    return Backtester(df, strats, FREQS, symbol=code, trade_from=warmup_start(df, warmup), route=route).run()


def print_run(run, focus):
    print('%s：%d 根 1 分钟K线（%s → %s），预热到 %s；%s' % (
        run.symbol, run.n, str(run.times[0])[:10], str(run.times[-1])[:10], str(run.times[run.trade_from])[:10],
        run.config.describe()))
    if run.adjustments:
        print('除权缺口（自动复权）：' + '；'.join('%s 因子 %.4f' % (str(t)[:10], f) for _, t, f, _c in run.adjustments))
    for r in run:
        print('  ' + metrics_line(r.metrics(run)))
    print()
    print(run[focus].report(run))


def _spread(vals, gap):
    """把一串标签的 y 值从小到大排开，相邻至少差 gap（右端的直接标注不重叠）。返回与输入同序的新 y。"""
    order = sorted(range(len(vals)), key=lambda k: vals[k])
    out = list(vals)
    for a, b in zip(order, order[1:]):
        if out[b] - out[a] < gap:
            out[b] = out[a] + gap
    return out


def _bar_of(bars, date, end=False):
    import pandas as pd
    if not date:
        return None
    t = pd.Timestamp(date) + (pd.Timedelta(days=1) if end else pd.Timedelta(0))
    for k, b in enumerate(bars):
        if b.time >= t:
            return k - 1 if end else k
    return len(bars) - 1


def draw_run(run, focus, path, chart_from=None, chart_to=None):
    plt = setup_matplotlib()
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Rectangle
    res = run[focus]
    lv = getattr(res.strategy, 'level', '30min')
    ml = run.ml
    an = ml[lv]
    bars = an.raw_bars
    li = lambda i: ml.level_index(lv, i)                          # noqa: E731
    rec = hasattr(ml, 'name_of')
    fig = plt.figure(figsize=(16, 10.4), facecolor=C['surface'])
    gs = fig.add_gridspec(2, 1, height_ratios=[1.75, 1], hspace=0.2, left=0.055, right=0.9, top=0.93, bottom=0.06)
    ax = fig.add_subplot(gs[0])
    ax.set_facecolor(C['surface'])
    x0 = max(li(run.trade_from), _bar_of(bars, chart_from) or 0)
    x1 = _bar_of(bars, chart_to, end=True)
    x1 = len(bars) - 1 if x1 is None else x1
    per = max(1, (x1 - x0 + 1) // 1400)                       # 递归路线是 1 分钟K线：太多时并成列画（只是画法）
    segs = []
    for k in range(x0, x1 + 1, per):
        g = bars[k:min(x1 + 1, k + per)]
        x = k + (len(g) - 1) / 2.0
        segs.append([(x, min(b.low for b in g)), (x, max(b.high for b in g))])
    ax.add_collection(LineCollection(segs, colors=C['raw'], linewidths=1.0, zorder=2))
    for p in an.pivots:
        if p.end.raw_index < x0 or p.start.raw_index > x1:
            continue
        a, b = max(x0, p.start.raw_index), p.end.raw_index
        ax.add_patch(Rectangle((a, p.zd), b - a, p.zg - p.zd, facecolor=C['accent'], alpha=0.10, edgecolor=C['accent'],
                               lw=1.0, zorder=1))
    for s in an.segments:
        if s.end.raw_index < x0 or s.start.raw_index > x1:
            continue
        ax.plot([s.start.raw_index, s.end.raw_index], [s.start.price, s.end.price], color=C['ink'], lw=1.3,
                alpha=0.75, zorder=3, ls='-' if s.is_confirmed else (0, (5, 3)))
    for t in res.trades:
        e, x = li(t.entry_at), li(t.exit_at) if t.exit_at is not None else len(bars) - 1
        if x < x0 or e > x1:
            continue
        ax.axvspan(e, x, color=C['accent'], alpha=0.08, lw=0, zorder=0)
        ax.plot([e], [t.entry_price], marker='^', markersize=10, color=C['accent'], markeredgecolor=C['surface'],
                markeredgewidth=1.2, zorder=6)
        for f in t.exits:
            ax.plot([li(f.at)], [f.price], marker='v', markersize=10, color=C['accent2'], markeredgecolor=C['surface'],
                    markeredgewidth=1.2, zorder=6)
            ax.text(li(f.at), f.price * 1.012, f.tag, color=C['ink'], fontsize=8.6, ha='center', va='bottom', zorder=7,
                    clip_on=True)
        ax.text(e, t.entry_price * 0.985, '%+.1f%%' % (t.ret * 100), color=C['ink'], fontsize=8.8, ha='center',
                va='top', zorder=7, fontweight='bold', clip_on=True)
    ax.set_xlim(x0 - 3, x1 + 3)
    lo = min(b.low for b in bars[x0:x1 + 1])
    hi = max(b.high for b in bars[x0:x1 + 1])
    ax.set_ylim(lo - (hi - lo) * 0.07, hi + (hi - lo) * 0.06)
    ticks = list(range(x0, x1 + 1, max(1, (x1 - x0) // 8)))
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(bars[k].time)[:10] for k in ticks], fontsize=8.6, color=C['ink2'])
    ax.tick_params(axis='y', labelsize=8.6, colors=C['ink2'])
    for sp in ax.spines.values():
        sp.set_color(C['axis'])
    ax.grid(axis='y', color=C['grid'], lw=0.8)
    m = res.metrics(run)
    what = ('1 分钟K线（每根竖线 = %d 根）与递归出的 %s级别：' % (per, lv)) if rec else ('%s K线：' % lv)
    unit = '次级别走势' if rec else '线段'
    ax.set_title('%s %s%s\n▲ 买入 ▼ 卖出（标出场规则），数字 = 这笔收益，浅色带 = 持仓；%s、中枢是数据结束时的划分，'
                 '交易当时用的是当时的结构（逐步重放见回放页 Step 10）' % (run.symbol, what, res.strategy.describe(), unit),
                 loc='left', fontsize=10.2, color=C['ink'], pad=8, linespacing=1.5)
    # ---- 权益
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor(C['surface'])
    init = run.config.initial_cash
    ends = [i for i in run.day_ends if i >= run.trade_from]
    xs = [li(i) for i in ends]
    names = [focus] + [r.name for r in run if r.name not in (focus, 'BH')]
    labels = []
    lo2, hi2 = 1.0, 1.0
    for k, name in enumerate(names[:3]):
        r = run[name]
        ys = [r.equity[i] / init for i in ends]
        ax2.plot(xs, ys, color=SERIES[k], lw=2.0 if k == 0 else 1.5, zorder=4 - k * 0.1, label=name)
        labels.append((ys[-1], '%s %+.0f%%' % (name, (ys[-1] - 1) * 100)))
        lo2, hi2 = min(lo2, min(ys)), max(hi2, max(ys))
    bh = run.benchmark()
    if bh is not None:
        ys = [bh.equity[i] / init for i in ends]
        ax2.plot(xs, ys, color=C['muted'], lw=1.4, ls=(0, (5, 3)), label='买入持有', zorder=2)
        labels.append((ys[-1], '买入持有 %+.0f%%' % ((ys[-1] - 1) * 100)))
        lo2, hi2 = min(lo2, min(ys)), max(hi2, max(ys))
    ys_lab = _spread([v for v, _ in labels], (hi2 - lo2) * 0.075)
    for y, (_, text) in zip(ys_lab, labels):
        ax2.text(xs[-1] + (xs[-1] - xs[0]) * 0.008, y, text, color=C['ink'], fontsize=8.6, va='center', clip_on=False)
    if x0 > li(run.trade_from) or x1 < len(bars) - 1:
        ax2.axvspan(x0, x1, color=C['ink'], alpha=0.05, lw=0, zorder=0)
    ax2.axhline(1.0, color=C['axis'], lw=0.9)
    ax2.legend(loc='upper left', fontsize=8.6, frameon=False)
    ax2.grid(axis='y', color=C['grid'], lw=0.8)
    ax2.tick_params(labelsize=8.6, colors=C['ink2'])
    for sp in ax2.spines.values():
        sp.set_color(C['axis'])
    ax2.set_title('权益（初始 = 1，每天收盘）：%s 总收益 %+.1f%%、%d 笔、胜率 %.0f%%、最大回撤 %.1f%%、持仓时间 %.0f%%' % (
        focus, m['total'] * 100, m['trades'], (m['win'] or 0) * 100, m['mdd'] * 100, m['exposure'] * 100),
        loc='left', fontsize=10.2, color=C['ink'], pad=6)
    ax2.set_xlim(xs[0] - 3, xs[-1] + 3)
    ax2.tick_params(axis='x', labelsize=8.6, colors=C['ink2'])
    t2 = list(range(xs[0], xs[-1] + 1, max(1, (xs[-1] - xs[0]) // 8)))
    ax2.set_xticks(t2)
    ax2.set_xticklabels([str(bars[min(k, len(bars) - 1)].time)[:10] for k in t2], fontsize=8.6, color=C['ink2'])
    fig.savefig(path, dpi=150, facecolor=C['surface'])
    plt.close(fig)
    return path


# ============================================================================ 统计图
def levels_of(t):
    """交易表里出现的级别（递归路线 1分钟 / 5分钟 / 30分钟，多周期联立 1min / 5min / 30min）。"""
    have = {s.split('@')[1] for s in t['strategy'] if '@' in s}
    return [lv for lv in ('1分钟', '5分钟', '30分钟', '日线', '1min', '5min', '30min') if lv in have]


def draw_stats(trades_csv, path, min_trades=15):
    """每个操作级别一行小图（各自的横轴：持有时间不同，收益的量级不同）：左 = 每笔平均收益对随机入场，右 = 入场比买点晚多少。"""
    import pandas as pd
    plt = setup_matplotlib()
    t = pd.read_csv(trades_csv)
    t = t[t['strategy'] != 'BH']
    order = ['B1', 'B2', 'B3', 'B3A', 'B3N', 'PB', 'NEST', 'SL', 'B3+x', 'B3N+x', 'PB+x', 'NEST+x']
    levels = []
    for lv in levels_of(t):
        rows = []
        for name, d in t[t['strategy'].str.endswith('@' + lv)].groupby('strategy'):
            if len(d) < min_trades:
                continue
            e = name.split('@')[0]
            rows.append((name, e, len(d), d['ret'].mean() * 100, d['rand'].mean() * 100,
                         d['entry_gap'].median() * 100 if d['entry_gap'].notna().any() else None,
                         (d['rank'] > 0.5).mean(), d['days'].mean()))
        rows.sort(key=lambda r: order.index(r[1]) if r[1] in order else 99)
        if rows:
            levels.append((lv, rows))
    heights = [len(r) + 1.6 for _, r in levels]
    fig = plt.figure(figsize=(16, 0.36 * sum(heights) + 2.2), facecolor=C['surface'])
    gs = fig.add_gridspec(len(levels), 2, height_ratios=heights, width_ratios=[1.6, 1], hspace=0.55, wspace=0.28,
                          left=0.09, right=0.97, top=0.9, bottom=0.05)
    for row, (lv, rows) in enumerate(levels):
        ax = fig.add_subplot(gs[row, 0])
        ys = list(range(len(rows)))[::-1]
        lo = min(min(r[3], r[4]) for r in rows)
        hi = max(max(r[3], r[4]) for r in rows)
        span = (hi - lo) or 1.0
        for y, r in zip(ys, rows):
            name, e, n, mr, rr, gap, beat, days = r
            ax.plot([rr, mr], [y, y], color=C['axis'], lw=1.6, zorder=1)
            ax.plot([rr], [y], marker='o', markersize=8.5, markerfacecolor=C['surface'], markeredgecolor=C['muted'],
                    markeredgewidth=1.6, zorder=3)
            ax.plot([mr], [y], marker='o', markersize=8.5, color=C['accent'], markeredgecolor=C['surface'],
                    markeredgewidth=1.2, zorder=4)
            ax.text(max(mr, rr) + span * 0.04, y, '%d 笔 · 平均持有 %.1f 天 · 胜过随机 %.0f%%' % (n, days, beat * 100),
                    fontsize=8.4, color=C['ink2'], va='center')
        ax.set_xlim(min(lo, 0) - span * 0.08, hi + span * 0.75)
        ax.set_ylim(-0.7, len(rows) - 0.3)
        ax.set_yticks(ys)
        ax.set_yticklabels([r[0] for r in rows], fontsize=9, color=C['ink'])
        ax.axvline(0, color=C['axis'], lw=1.0)
        ax.grid(axis='x', color=C['grid'], lw=0.8)
        ax.tick_params(axis='x', labelsize=8.4, colors=C['ink2'])
        ax.tick_params(axis='y', length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title('操作级别 %s：每笔平均收益（%%，扣费用与滑点）' % lv, loc='left', fontsize=10.2, color=C['ink'], pad=6)
        ax2 = fig.add_subplot(gs[row, 1])
        gaps = [(y, r[5]) for y, r in zip(ys, rows) if r[5] is not None]
        ax2.barh([y for y, _ in gaps], [v for _, v in gaps], height=0.56, color=C['accent'], zorder=2)
        top = max([v for _, v in gaps] + [1.0])
        for y, v in gaps:
            ax2.text(v + top * 0.02, y, '%.1f%%' % v, fontsize=8.4, color=C['ink2'], va='center')
        for y, r in zip(ys, rows):
            if r[5] is None:
                ax2.text(top * 0.02, y, '（没有买点价位）', fontsize=8.4, color=C['muted'], va='center')
        ax2.set_ylim(-0.7, len(rows) - 0.3)
        ax2.set_xlim(0, top * 1.22)
        ax2.set_yticks([])
        ax2.grid(axis='x', color=C['grid'], lw=0.8, zorder=0)
        ax2.tick_params(axis='x', labelsize=8.4, colors=C['ink2'])
        for sp in ax2.spines.values():
            sp.set_visible(False)
        ax2.set_title('入场价高出买点价位（中位数，%）', loc='left', fontsize=10.2, color=C['ink'], pad=6)
    fig.legend(handles=[plt.Line2D([], [], marker='o', ls='', markersize=8, color=C['accent'], label='程式的交易'),
                        plt.Line2D([], [], marker='o', ls='', markersize=8, markerfacecolor=C['surface'],
                                   markeredgecolor=C['muted'], label='随机入场（同一只股票、同样的持有根数，每笔 400 次）')],
               loc='upper left', bbox_to_anchor=(0.09, 0.955), ncol=2, fontsize=9, frameon=False)
    rec = any(lv.endswith('分钟') for lv in levels_of(t))
    fig.suptitle('Step 10：26 只股票、2025-03 至 2026-10，1 分钟数据逐根回测（%s；第 k 根收盘下单、第 k+1 根开盘成交）；'
                 '只列交易不少于 %d 笔的程式' % ('级别由递归得到' if rec else '多周期联立', min_trades), x=0.01, ha='left', fontsize=12.5, color=C['ink'],
                 fontweight='bold')
    fig.savefig(path, dpi=150, facecolor=C['surface'])
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='300308.SZ')
    ap.add_argument('--strategy', default='B3@5分钟')
    ap.add_argument('--others', default='B3@30分钟,NEST@5分钟')
    ap.add_argument('--route', default='recursive', choices=['recursive', 'multi'])
    ap.add_argument('--chart-from', default='', help='K线图从哪天画起（YYYY-MM-DD），默认整段')
    ap.add_argument('--chart-to', default='', help='K线图画到哪天')
    ap.add_argument('--source', default='local', choices=['local', 'long', 'tushare'],
                    help='long：cl_testdata_long（2019 年起，前复权；专题 2）')
    ap.add_argument('--warmup', type=int, default=20, help='预热的交易日数')
    ap.add_argument('--list', action='store_true', help='只打印，不画图')
    ap.add_argument('--stats', default='', help='stats_step10.py 写的交易表（CSV）：画统计图')
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.stats:
        print(draw_stats(a.stats, a.out or os.path.join(OUT, 'step10_stats.png')))
        return
    others = [x for x in a.others.split(',') if x]
    run = run_one(a.code, a.strategy, others, a.source, a.route, a.warmup)
    print_run(run, a.strategy)
    if not a.list:
        path = a.out or os.path.join(OUT, 'step10_%s_%s.png' % (a.code.replace('.', ''), slug(a.strategy)))
        print(draw_run(run, a.strategy, path, a.chart_from or None, a.chart_to or None))


if __name__ == '__main__':
    main()
