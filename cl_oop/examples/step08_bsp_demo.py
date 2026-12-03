# -*- coding: utf-8 -*-
"""
Step 8 演示：一、二、三类买卖点（和盘整背驰点），每个点的点位、出现、成立、确认时刻。

    python examples/step08_bsp_demo.py                                  # 默认 300308.SZ 5 分钟：一卖、二卖附近（--pick top）
    python examples/step08_bsp_demo.py --code 601318.SH --pick bottom   # 一买、二买附近
    python examples/step08_bsp_demo.py --code 002466.SZ --pick small    # 小转大的第二类买卖点（L53 第7段）
    python examples/step08_bsp_demo.py --code 300418.SZ --pick b3       # 第一个中枢的第三类买点，其后新生
    python examples/step08_bsp_demo.py --window 15000:16500             # 直接给K线范围
    python examples/step08_bsp_demo.py --list                           # 只列出全部买卖点，不画图
    python examples/step08_bsp_demo.py --upto 12000                     # 只喂到第 12000 根K线，看那一刻的当下

做四件事：
    1. 逐根K线跑一遍（ChanAnalyzer 自动跟踪，没有未来函数），列出每个买卖点：种类、点位（价格、时间）、状态与原因、
       出现 / 成立 / 确认的K线、lag（点位到成立隔了多少根）、结局；第二类另列依据与位置，第三类另列序号；
    2. 汇总：每类出现、成立过、失效的个数，结局的计数；
    3. 选一段画 docs/img/step08_<代码>_<周期>_<pick>.png：
         上 = K线、线段、中枢（蓝框）、全部买卖点（实心 = 三类买卖点，空心 = 盘整背驰点，灰 × = 失效），点线连到成立的
              那根K线（那时的收盘价）；
         下 = 确认时刻：每个点一行，● 点位、细条候选、中条已成立、粗条已确认、× 失效——横轴与上图相同；
       --pick：top 一卖及其后的二卖（默认）、bottom 一买及其后的二买、small 小转大的二买二卖、b3 第一个中枢的三买三卖；
    4. 当下：数据最后一根K线收盘时还有效的点。
"""
import argparse
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.core.bsp import OUTCOME_LABEL, POSITION_LABEL  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402


def num(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def when(an, k):
    if k is None or k < 0 or k >= len(an.raw_bars):
        return '—'
    return str(an.raw_bars[k].time)[5:16]


def analyze(df, code, freq, upto=None):
    an = ChanAnalyzer(symbol=code, freq=freq)
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an


def detail(p):
    k = p.kind.cls
    if k == 2:
        return '依据 %s，%s' % ({'b1': '一类点 #%s' % p.info.get('basis_index'), 'small': '小转大'}[p.info['basis']],
                             POSITION_LABEL[p.side].get(p.info.get('position'), ''))
    if k == 3:
        return '第 %d 个中枢%s' % (p.info.get('order', 1), '' if p.info.get('beyond') else '，回试进了震荡区间')
    if k in (0, 1):
        lays = [x for x in p.info.get('layers', []) if x > 0]
        return '区间套到%s' % ('、'.join({1: '线段层', 2: '笔层'}[x] for x in lays)) if lays else '只有中枢层'
    return ''


def print_all(an):
    print('\n买卖点（%d 个）：' % len(an.bsps))
    print('  %-4s %-6s %-9s %-12s %-14s %-6s %-6s %-6s %-5s %-14s %s' % (
        '#', '种类', '价格', '时间', '状态', '出现', '成立', '确认', 'lag', '结局', '细节'))
    for p in an.bsps:
        st = p.status.label + ('·' + p.reason if p.reason else '')
        oc = OUTCOME_LABEL.get(p.outcome, '') if p.outcome else ''
        print('  %-4d %-6s %-9s %-12s %-14s %-6s %-6s %-6s %-5s %-14s %s' % (
            p.index, p.kind.short, num(p.price), when(an, p.point_at), st, p.first_at,
            p.ended_at if p.ended_at is not None else '—', p.confirmed_at if p.confirmed_at is not None else '—',
            p.lag if p.lag is not None else '—', oc + ('' if p.final or not oc else '（暂定）'), detail(p)))
    E = [p for p in an.bsps if p.was_ended]
    print('\n汇总：出现 %s；成立过 %s；失效 %s' % (
        dict(Counter(p.kind.short for p in an.bsps)), dict(Counter(p.kind.short for p in E)),
        dict(Counter('%s·%s' % (p.kind.short, p.reason) for p in an.bsps if p.reason))))
    print('结局：%s' % dict(Counter('%s·%s' % (p.kind.short, OUTCOME_LABEL[p.outcome]) for p in E if p.outcome)))


def pick_window(an, pick, nth=1):
    """按 --pick 选一段：返回 (x0, x1, 主角)。"""
    P = an.bsps
    E = [p for p in P if p.was_ended]
    cands = []
    if pick in ('top', 'bottom'):
        side = -1 if pick == 'top' else 1
        for p in E:
            if p.kind.cls == 1 and p.side == side:
                b2 = [q for q in E if q.kind.cls == 2 and q.basis is p]
                cands.append((0 if b2 else 1, -(p.outcome is not None), p.index, p, b2))
    elif pick == 'small':
        for p in E:
            if p.kind.cls == 2 and p.info.get('basis') == 'small' and p.is_live:
                cands.append((0 if p.outcome == 'beyond' else 1, p.index, p.index, p, []))
    else:
        for p in E:
            if p.kind.cls == 3 and p.is_live and p.info.get('order') == 1 and p.outcome == 'new':
                cands.append((0 if p.info.get('follow') == 'beyond' else 1, p.index, p.index, p, []))
    if not cands:
        return None
    cands.sort(key=lambda x: x[:3])
    _, _, _, p, rel = cands[min(nth, len(cands)) - 1]
    z = max([q.confirmed_at or q.ended_at or q.point_at for q in [p] + rel])
    if p.kind.cls in (1, 2):                                    # 从 c（或 B 的最后一段）之前一点开始，b 太长时不必全画
        c0 = p.record.c.start.raw_index
        cp = p.record.last
        a = max(cp.b.start.raw_index if cp is not None else p.pivot.start.raw_index, c0 - int(1.1 * (z - c0)))
    else:
        a = p.pivot.start.raw_index
    span = max(40, z - a)
    return max(0, a - int(span * 0.05)), min(len(an.raw_bars) - 1, z + int(span * 0.3)), p


def figure(an, code, freq, x0, x1, hero, out):
    closes = [b.close for b in an.raw_bars]
    pts = [p for p in an.bsps if x0 <= p.point_at <= x1]
    head = ''
    if hero is not None:
        head = '：%s（%s）' % (hero.label(), when(an, hero.point_at))
    title = ('%s %s 第 %d–%d 根K线的买卖点%s\n点位在哪里、什么时候出现、成立、确认（成立 = 决定点位的那段线段结束；之前只是候选）' % (
        code, freq, x0, x1, head))
    n = max(3, len(pts))
    c = ChanChart(an.raw_bars, x0, x1, freq=freq, rows=2, height=9.6 + 0.24 * n, width=15.5,
                  height_ratios=[2.5, 0.42 + 0.11 * n], title=title)
    ax = c.new_axes('K线（灰）、线段（粗黑）、中枢（蓝框，↑ ↓ 扩 = 与前一个中枢的关系）')
    c.draw_raw(ax)
    bars = an.raw_bars[x0:x1 + 1]
    lo, hi = min(b.low for b in bars), max(b.high for b in bars)
    sp = hi - lo
    wrap = []
    if hero is not None:                                        # 说明文字按约 92 个字折行
        s = hero.explain()
        while len(s) > 92:
            k = max(s.rfind('；', 0, 92), s.rfind('，', 0, 92), s.rfind('。', 0, 92))
            k = k + 1 if k > 30 else 92
            wrap.append(s[:k])
            s = s[k:]
        wrap.append(s)
        wrap = wrap[:9]
    box_top = hero is not None and hero.side > 0                # 说明框放在点位的另一边，按行数留出地方
    room = 0.22 + 0.075 * len(wrap)
    ax.set_ylim(lo - sp * (0.16 if box_top or hero is None else room), hi + sp * (room if box_top else 0.14))
    segs = [s for s in an.segments if s.end.raw_index >= x0 and s.start.raw_index <= x1]
    c.draw_segments_raw(ax, segs, mark_case=False, mark_start=False, lw_scale=0.8)
    piv = [p for p in an.pivots if p.end.raw_index >= x0 and p.start.raw_index <= x1]
    c.draw_pivots_raw(ax, piv, third=False, labels=False, alpha=0.1)
    for p in piv:
        tag = {'up': ' ↑', 'down': ' ↓', 'expand': ' 扩'}.get(p.relation.value, '') if p.relation is not None else ''
        ax.annotate('#%d%s%s' % (p.index, tag, ' 9+' if p.upgraded else ''), (max(p.start.raw_index, x0), p.zg),
                    xytext=(2, 3), textcoords='offset points', ha='left', va='bottom', fontsize=8,
                    color=c.c['accent'], zorder=9)
    c.draw_bsps_raw(ax, pts, closes=closes, when=lambda k: when(an, k), fs=8.0)
    if hero is not None:
        top = hero.side > 0                                   # 买点在图的下方：说明放上面；卖点放下面
        ax.text(0.01, 0.985 if top else 0.02, '\n'.join(wrap), transform=ax.transAxes, fontsize=8.2,
                color=c.c['ink'], va='top' if top else 'bottom', ha='left', linespacing=1.45, zorder=13,
                bbox=dict(boxstyle='round,pad=0.45', facecolor=c.c['surface'], edgecolor=c.bsp_color(hero), lw=1.3,
                          alpha=0.95))
    ax2 = c.new_axes('确认时刻（横轴同上）：lag = 点位到成立隔了多少根K线')
    rows = c.draw_bsp_timeline(ax2, pts, len(an.raw_bars) - 1)
    ax2.set_ylim(-len(rows) - 1.9, 0.8)
    c.legend(ax2, c.bsp_legend_items() + c.bsp_timeline_legend_items(), loc='lower right', ncol=6)
    return c.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='300308.SZ')
    ap.add_argument('--freq', default='5min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根原始K线（模拟当下），默认全部')
    ap.add_argument('--pick', default='top', choices=['top', 'bottom', 'small', 'b3'],
                    help='top 一卖及其后的二卖（默认）/ bottom 一买及其后的二买 / small 小转大的二买二卖 / b3 第一个中枢的三买三卖')
    ap.add_argument('--nth', type=int, default=1, help='画第几个例子')
    ap.add_argument('--window', default='', help='直接给K线范围 a:b（优先于 --pick）')
    ap.add_argument('--list', action='store_true', help='只列出，不画图')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    an = analyze(df, a.code, a.freq, a.upto)
    print(an)
    print_all(an)
    live = an.live_bsps
    print('\n当下（#%d 收盘）还有效的点：' % (len(an.raw_bars) - 1))
    for p in live[-6:]:
        print('  · ' + p.explain())
    if a.list:
        return
    if a.window:
        x0, x1 = (int(v) for v in a.window.split(':'))
        hero, tag = None, 'w%d' % x0
    else:
        got = pick_window(an, a.pick, a.nth)
        if got is None:
            print('\n这段数据里没有合适的例子（--pick %s），不画图。' % a.pick)
            return
        x0, x1, hero = got
        tag = a.pick
    out = a.out or os.path.join(a.img, 'step08_%s_%s_%s.png' % (a.code.replace('.', ''), a.freq, tag))
    print('\n图：%s' % figure(an, a.code, a.freq, x0, x1, hero, out))


if __name__ == '__main__':
    main()
