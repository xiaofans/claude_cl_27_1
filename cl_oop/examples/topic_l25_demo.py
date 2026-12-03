# -*- coding: utf-8 -*-
"""
专题 L25 第7段演示：标准的两个中枢的上涨——入场点（第二类、第三类买点）与背驰出场（第一类卖点）。

    python examples/topic_l25_demo.py                                  # 默认 300418.SZ 5 分钟，本地数据
    python examples/topic_l25_demo.py --code 600036.SH --freq 1min
    python examples/topic_l25_demo.py --code 300418.SZ --source tushare
    python examples/topic_l25_demo.py --pick 2                          # 换一个例子（按质量排序的第 2 个）
    python examples/topic_l25_demo.py --list                            # 只列出全部趋势和买卖点，不画图

做三件事：
    1. 逐根K线跑一遍（TrendTracker，没有未来函数），列出数据里全部"两个及以上中枢的趋势"、每个买卖点的点位、
       第一次能认出它的K线、成立的K线和结局；
    2. 挑一个例子画 docs/img/topic_l25_<代码>_<周期>.png（默认挑：两个中枢的上涨，c 段背驰、之后回到 B，
       三项力度弱得最多的那个）。图冻结在"一卖最后一次还在"的那根K线——当时能看到的线段、中枢、买卖点都按那一刻画，
       之后的走势画成淡色，看一卖之后是不是回到 B：
         上 = K线、线段、中枢 A / B、入场点与出场点（标注点位和第一次能认出的时间）；
         下 = MACD（5 分钟图默认看 30 分钟的 MACD，见 TrendParams.macd_period）与 b、c 两段的力度比较；
    3. 当下：数据最后一根K线收盘时，处在 L25 第7段的哪一步、接下来看什么（describe_now）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.topics import analyze, describe_now  # noqa: E402
from chanlun_oop.topics.two_pivot_trend import OUTCOME_LABEL, SHORT, STATUS_LABEL  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402


def num(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def m4(x):
    return '%.3g' % x


def when(an, k):
    """原始K线 #k 的时间（月-日 时:分）。"""
    if k is None or k < 0 or k >= len(an.raw_bars):
        return '—'
    return str(an.raw_bars[k].time)[5:16]


# ============================================================================ 列表
def print_all(an, tr):
    print('MACD：%s' % tr.macd.label)
    print('\n趋势（截至最后一根K线；Step 5 的中枢里，连续两个及以上同向的中枢）：')
    for run in tr.snapshot.runs:
        print('  %s：中枢 #%d–#%d，起点 %s %s（#%d）' % (run.label, run.first, run.last, '最低' if run.direction > 0 else '最高',
                                                 num(run.start.price), run.start.at))
    print('\n买卖点（点位 · 第一次认出 · 成立 · 结局）：')
    for r in tr.signals():
        s = r.last
        if s.kind not in ('B1', 'B2', 'B3', 'S1'):
            continue
        extra = ''
        if s.kind in ('B3', 'S3'):
            extra = '第 %d 个中枢' % s.order
        elif s.kind in ('B2', 'S2'):
            extra = 'MACD 形态 %d/2%s%s' % (s.grade, '，与三买重合' if s.info['coincide'] else '',
                                          '，紧跟一买（当下可认出）' if r.realtime else '，事后指认')
        else:
            extra = '弱于 b %d/3，第 %d 个中枢之后' % (s.grade, s.order)
        print('  %s %-8s #%-6d %s · 认出 #%-6d %s · 成立 %s · %s · %s' % (
            s.short, num(s.price), s.at, s.time[5:], r.known, when(an, r.known),
            ('#%d' % r.established_at) if r.established_at is not None else '—',
            OUTCOME_LABEL.get(r.outcome, '还在' if r.active else '—') if r.outcome else ('还在（%s）' % STATUS_LABEL[s.status]
                                                                                    if r.active else '—'),
            extra))


def candidates(tr, kind='S1'):
    """可以画的例子：趋势里的一卖（kind='B1'：下跌里的一买），按"结局是回到 B、第 2 个中枢、弱的项数多、
    二买（二卖）标准"排序。"""
    recs = tr.signals([kind])
    b2 = {r.last.pivot: r for r in tr.signals(['B2' if kind == 'S1' else 'S2'])}

    def score(r):
        s = r.last
        A = s.pivot - (s.order - 1)
        q = b2.get(A)
        return ((r.outcome == 'returned') * 8 + (s.order == 2) * 4 + s.grade + (q is not None and q.last.ok) * 2
                + (r.outcome == 'third') * 1)
    return sorted(recs, key=score, reverse=True)


# ============================================================================ 图
def run_of(tr, pivot, d):
    for run in tr.snapshot.runs:
        if run.direction == d and run.first <= pivot <= run.last:
            return run
    return None


def mark(c, ax, x, y, buy, text, hollow=False, dy=None, fs=8.6, ha='center', dx=0):
    col = c.c['up'] if buy else c.c['down']
    lo, hi = ax.get_ylim()
    off = (hi - lo) * 0.028
    yy = y - off if buy else y + off
    ax.plot([x], [yy], marker='^' if buy else 'v', markersize=10.5, zorder=12,
            markerfacecolor=c.c['surface'] if hollow else col, markeredgecolor=col, markeredgewidth=1.8)
    dy = dy if dy is not None else (-12 if buy else 12)
    ax.annotate(text, (x, yy), xytext=(dx, dy), textcoords='offset points', ha=ha, va='top' if dy < 0 else 'bottom',
                fontsize=fs, color=col, fontweight='bold', zorder=12,
                bbox=dict(boxstyle='round,pad=0.18', facecolor=c.c['surface'], edgecolor='none', alpha=0.85))


def leg_label(c, ax, leg, text, side=1, fs=10.5, frac=0.5):
    x = leg.start.at + (leg.end.at - leg.start.at) * frac
    y = leg.start.price + (leg.end.price - leg.start.price) * frac
    ax.annotate(text, (x, y), xytext=(-9 * side, 9 * side), textcoords='offset points', ha='center', va='center',
                fontsize=fs, color=c.c['ink'], fontweight='bold', zorder=11, style='italic',
                bbox=dict(boxstyle='round,pad=0.12', facecolor=c.c['surface'], edgecolor='none', alpha=0.8))


def figure_example(df, code, freq, rec, full_an, full_tr, out):
    """把一个趋势背驰（rec：一卖或一买的 SignalRecord）所在的两个中枢的趋势画出来，冻结在当时。"""
    sig = rec.last
    d = -sig.side                                              # 一卖 → 上涨里（d=1）；一买 → 下跌里（d=-1）
    up = d > 0
    t = rec.seen                                               # 回到 B / 被否定：冻结在背驰最后一次还在的那根K线
    if rec.outcome == 'third' and rec.outcome_at is not None:  # 构成 B 的三类买卖点：冻结在它成立时
        t = rec.outcome_at
    an, tr = analyze(df.iloc[:t + 1], code, freq)              # 冻结在 t：与逐根跑到 t 时的状态完全相同
    run = run_of(tr, sig.pivot, d)
    if run is None:
        raise SystemExit('冻结在 #%d 时找不到这段趋势' % t)
    A, B = an.pivots[run.first], an.pivots[sig.pivot]
    cp = next(x for x in run.comps if x.pivot == B.index)
    w = dict(two='二买' if up else '二卖', three='三买' if up else '三卖', one='一卖' if up else '一买',
             trend='上涨' if up else '下跌', first='u1' if up else 'd1', second='d1' if up else 'u1',
             start='起点 L' if up else '起点 H', ext='最高' if up else '最低', bar='红柱' if up else '绿柱',
             back='回试' if up else '回抽', k2='B2' if up else 'S2', k3='B3' if up else 'S3')
    first = min(run.start.at, A.start.raw_index)
    span = t - first
    x0 = max(0, first - int(span * 0.06))
    x1 = min(len(full_an.raw_bars) - 1, t + int(span * 0.30))
    recs = {r.key: r for r in tr.signals()}
    full = {r.key: r for r in full_tr.signals()}
    final = full.get(sig.key, rec)
    title = ('%s %s：标准的两个中枢的%s（L25 第7段）——%s\n冻结在 #%d（%s）收盘：线段、中枢、买卖点都是那一刻能看到的；'
             '之后的走势画成淡色' % (code, freq, w['trend'], '入场点与背驰出场' if up else '下跌结束时的第一类买点（入场）',
                                  t, when(full_an, t)))
    c = ChanChart(full_an.raw_bars, x0, x1, freq=freq, rows=2, height=12.5, width=15.5, height_ratios=[2.3, 1.25],
                  title=title)
    ax = c.new_axes('K线（灰）、线段（粗黑）、中枢 A / B（蓝框 [ZD, ZG]，细虚线 GG / DD）；▲ 买点、▼ 卖点'
                    '（实心 = 已成立，空心 = 候选），括号里是能认出、成立的K线')
    c.draw_raw(ax, upto=t)
    lo = min(b.low for b in full_an.raw_bars[x0:x1 + 1])
    hi = max(b.high for b in full_an.raw_bars[x0:x1 + 1])
    sp = hi - lo
    ax.set_ylim(lo - sp * 0.17, hi + sp * 0.14)
    segs = [x for x in an.segments if x.end.raw_index >= x0 and x.start.raw_index <= x1]
    c.draw_segments_raw(ax, segs, mark_case=False, mark_start=False, lw_scale=0.85)
    piv = [p for p in an.pivots if p.end.raw_index >= x0 and p.start.raw_index <= x1]
    c.draw_pivots_raw(ax, [p for p in piv if p.index not in (A.index, B.index)], third=False, labels=False,
                      alpha=0.05, color=c.c['muted'])
    c.draw_pivots_raw(ax, [A, B], third=False, labels=False, gg_dd=True, alpha=0.13)
    for p, name in ((A, 'A'), (B, 'B')):
        ax.annotate(name, (p.start.raw_index, p.zg), xytext=(3, 4), textcoords='offset points', ha='left',
                    va='bottom', fontsize=17, color=c.c['accent'], fontweight='bold', zorder=11)
        ax.annotate('[%s, %s]' % (num(p.zd), num(p.zg)), (p.end.raw_index, p.zd), xytext=(-2, -4),
                    textcoords='offset points', ha='right', va='top', fontsize=8.2, color=c.c['accent'], zorder=11)
    if run.u1 is not None and run.u1.index != cp.b.index:
        leg_label(c, ax, run.u1, w['first'], side=d)
    if run.d1 is not None and run.d1.index != cp.b.index:
        leg_label(c, ax, run.d1, w['second'], side=-d)
    leg_label(c, ax, cp.b, 'b', side=d, fs=13)
    if cp.c is not None:
        leg_label(c, ax, cp.c, 'c', side=d, fs=13)
    S0 = run.start
    left = (S0.at - x0) < (x1 - x0) * 0.08                    # 起点靠近左边：标签往右放
    ax.annotate('%s %s' % (w['start'], num(S0.price)), (S0.at, S0.price), xytext=(8 if left else -6, -22 * d),
                textcoords='offset points', ha='left' if left else 'right', va='top' if up else 'bottom',
                fontsize=8.8, color=c.c['ink2'], arrowprops=dict(arrowstyle='-', color=c.c['muted'], lw=0.8))
    # 买卖点
    for key, r in recs.items():
        s = r.last
        if not (x0 <= s.at <= t) or (not r.active and r.outcome in ('reopened', 'revised', 'dissolved')):
            continue                                           # 已经撤销的信号不画
        buy = s.side > 0
        if s.kind == w['k2'] and s.pivot == A.index:
            known = '事后 #%d 认出' % r.known if not r.realtime else '紧跟%s，#%d 可认出' % (
                '一买' if up else '一卖', s.info['d1_ended_at'] or r.known)
            same = next((q for q in recs.values() if q.kind == w['k3'] and q.last.at == s.at and q.established_at),
                        None)
            if same is not None:                               # 同一个点也是前一个中枢的三类买卖点：当下就能认出
                known += '；它也是中枢 #%d 的%s，#%d 就成立' % (same.last.pivot, w['three'], same.established_at)
            mark(c, ax, s.at, s.price, buy, '%s %s\n（%s）' % (w['two'], num(s.price), known), dy=-16 * d, ha='left')
        elif s.kind == w['k3'] and s.pivot in (A.index, B.index):
            est = r.established_at
            est = '#%d 成立' % est if est is not None else '候选'
            if s.pivot == A.index:
                text = '%s（第一个中枢）%s\n（%s）' % (w['three'], num(s.price), est)
            elif final.outcome == 'third' and s.at > sig.at:
                text = '%s（第二个中枢）%s（%s）\n%s之后没回到 B：只是盘整背驰，\n%s（L24 第10段）' % (
                    w['three'], num(s.price), est, w['one'], '在这里回补' if up else '在这里卖出')
                mark(c, ax, s.at, s.price, buy, text, hollow=s.status == 'candidate', dy=-14 * d, ha='left', dx=12)
                continue
            else:
                text = '%s（第二个中枢）%s（%s）\n趋势后段（L79 第14段）' % (w['three'], num(s.price), est)
            mark(c, ax, s.at, s.price, buy, text, hollow=s.status == 'candidate', dy=-14 * d)
        elif s.kind == sig.kind and s.pivot == B.index:
            ws = '、'.join(n for n, k in zip(('黄白线', '面积', '高度'), s.info['weaker']) if k)
            kn = ('#%d 起是背驰段候选，点位随 c %s移' % (r.known, '上' if up else '下') if r.known < s.at
                  else '#%d 认出' % r.known)                     # 先认出、后来 c 又创新高（新低），点位跟着走
            mark(c, ax, s.at, s.price, buy, '%s（趋势背驰）%s\n%s弱于 b（%s）' % (w['one'], num(s.price), ws, kn),
                 hollow=s.status == 'candidate', dy=-2 * d, ha='right', dx=-14)
    # 结局
    corner = dict(xycoords='data', textcoords='axes fraction', fontsize=8.8, color=c.c['ink2'], zorder=13,
                  ha='right', va='bottom' if up else 'top',
                  bbox=dict(boxstyle='round,pad=0.35', facecolor=c.c['surface'], edgecolor=c.c['grid'], alpha=0.95),
                  arrowprops=dict(arrowstyle='-|>', color=c.c['muted'], lw=1.0))
    where = (0.985, 0.04) if up else (0.985, 0.96)
    if final.outcome == 'returned':
        oa = final.outcome_at
        ax.annotate('之后回到 B 的 [ZD, ZG]（#%d %s）：趋势背驰成立\nL24 第13段："一旦出现背驰，其回跌，一定至少重新回到B段的中枢里"'
                    % (oa, when(full_an, oa)), (oa, B.zg if up else B.zd), xytext=where, **corner)
    elif final.outcome == 'third':
        q = next((r for r in full.values() if r.kind == w['k3'] and r.last.pivot == B.index and r.last.at > sig.at),
                 None)
        target = (q.last.at, q.last.price) if q is not None else (t, B.zg if up else B.zd)
        ax.annotate('%s之后的%s没有回到 B 的 [ZD, ZG]，构成 B 的%s：这次只是盘整背驰\nL24 第10段：先出来，"如果回跌不重新跌回，'
                    '就在次级别的第一类买点回补"；L37 第4段' % (w['one'], w['back'], w['three']), target, xytext=where,
                    **corner)
    ax.axvline(t, color=c.c['accent2'], lw=1.1, ls=(0, (4, 3)), zorder=3)
    ax.annotate('当下 #%d（%s）' % (t, when(full_an, t)), (t, ax.get_ylim()[1]), xytext=(4, -4),
                textcoords='offset points', fontsize=8.5, color=c.c['accent2'], va='top')
    c.legend(ax, c.segment_legend_items()[:3] + c.pivot_legend_items()[:3], loc='upper left' if up else 'lower left',
             ncol=6, handlelength=3.4)

    # ---------------------------------------------------------------- MACD
    m = tr.macd
    ax2 = c.new_axes('%s：b、c 两段比力度——黄白线（DIF %s）、%s面积、%s高度（L25 第7段"1 黄白线 2 柱子面积 3 柱子高度"）'
                     % (m.label, w['ext'], w['bar'], w['bar']))
    c.draw_macd(ax2, m, upto=t, later=full_tr.macd)
    ylo, yhi = ax2.get_ylim()
    fb, fc = cp.fb, cp.fc
    def band(leg, text, level=0.0):
        ax2.axvspan(leg.start.at, leg.end.at, color=c.c['up'] if up else c.c['down'], alpha=0.09, zorder=1, lw=0)
        y = ylo + (yhi - ylo) * ((0.97 - level) if up else (0.03 + level))
        ax2.annotate(text, ((leg.start.at + leg.end.at) / 2, y), ha='center', va='top' if up else 'bottom',
                     fontsize=8.6, color=c.c['ink'], zorder=6,
                     bbox=dict(boxstyle='round,pad=0.2', facecolor=c.c['surface'], edgecolor='none', alpha=0.9))

    band(cp.b, 'b 段\n黄白线 %s · 面积 %s · 高度 %s' % (m4(fb.dif), m4(fb.area), m4(fb.height)))
    if fc is not None:
        ok = ['✓' if k else '×' for k in cp.weaker]
        near = abs((cp.c.start.at + cp.c.end.at) - (cp.b.start.at + cp.b.end.at)) / 2 < (x1 - x0) * 0.28
        band(cp.c, 'c 段（✓ = 弱于 b）\n黄白线 %s %s · 面积 %s %s · 高度 %s %s' % (
            m4(fc.dif), ok[0], m4(fc.area), ok[1], m4(fc.height), ok[2]), level=0.2 if near else 0.0)
        ax2.plot([fb.dif_at, fc.dif_at], [fb.dif, fc.dif], color=c.c['accent2'], lw=1.4, ls=(0, (4, 2)), zorder=5,
                 marker='o', markersize=5.5)
    ax2.axvspan(B.start.raw_index, B.end.raw_index, color=c.c['accent'], alpha=0.06, zorder=1, lw=0)
    right = (cp.zero_at - x0) > (x1 - x0) * 0.5                # 靠右时标签放到左边，避开图例
    ax2.annotate('B：黄白线回到0轴附近%s（DIF %s %s）' % (' ✓' if cp.near_zero else ' ×', '最低' if up else '最高',
                                                    m4(cp.zero)),
                 (cp.zero_at, cp.zero), xytext=(-16 if right else 16, -2 * d), textcoords='offset points',
                 ha='right' if right else 'left', va='center',
                 fontsize=8.4, color=c.c['accent'], zorder=6,
                 bbox=dict(boxstyle='round,pad=0.18', facecolor=c.c['surface'], edgecolor='none', alpha=0.85),
                 arrowprops=dict(arrowstyle='-|>', color=c.c['accent'], lw=0.9))
    b2 = next((r for r in recs.values() if r.kind == w['k2'] and r.last.pivot == A.index), None)
    if b2 is not None and run.u1 is not None and run.d1 is not None:
        info = b2.last.info
        ax2.axvspan(run.u1.start.at, run.d1.end.at, color=c.c['violet'], alpha=0.05, zorder=1, lw=0)
        if info['cross_at'] is not None:
            ax2.plot([info['cross_at']], [0], marker='o', markersize=6, color=c.c['violet'], zorder=6)
        hold = info['hold'] >= 0 if up else info['hold'] <= 0
        ax2.annotate('%s：%s 里黄白线%s0轴 %s，%s 里停在0轴%s %s' % (
            w['two'], w['first'], '上穿' if up else '下穿', '✓' if info['cross_at'] is not None else '×', w['second'],
            '上方' if up else '下方', '✓' if hold else '×'),
            (run.u1.start.at, ylo + (yhi - ylo) * (0.04 if up else 0.96)), ha='left', va='bottom' if up else 'top',
            fontsize=8.4, color=c.c['violet'], zorder=6,
            bbox=dict(boxstyle='round,pad=0.18', facecolor=c.c['surface'], edgecolor='none', alpha=0.85))
    ax2.axvline(t, color=c.c['accent2'], lw=1.1, ls=(0, (4, 3)), zorder=3)
    c.legend(ax2, c.macd_legend_items() + [('b、c 的 DIF %s点' % w['ext'], dict(color=c.c['accent2'], lw=1.4,
                                                                             ls=(0, (4, 2)), marker='o', markersize=5))],
             loc='lower right' if up else 'upper right', ncol=2)
    return c.save(out), t, run, cp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='300418.SZ')
    ap.add_argument('--freq', default='5min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--pick', type=int, default=1, help='画第几个例子（按质量排序）')
    ap.add_argument('--kind', default='S1', choices=['S1', 'B1'],
                    help='S1：两个中枢的上涨与它的一卖（默认）；B1：两个中枢的下跌与它结束时的一买')
    ap.add_argument('--outcome', default=None, choices=['returned', 'third', 'denied'],
                    help='只在这种结局的一卖里挑：returned 回到 B / third 构成 B 的三买 / denied 被否定')
    ap.add_argument('--list', action='store_true', help='只列出，不画图')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    an, tr = analyze(df, a.code, a.freq)
    print(an)
    print_all(an, tr)
    print('\n当下（#%d 收盘）：' % (len(an.raw_bars) - 1))
    for line in describe_now(an, tr):
        print('  ' + line)
    if a.list:
        return
    cands = [r for r in candidates(tr, a.kind) if a.outcome is None or r.outcome == a.outcome]
    if not cands:
        print('\n这段数据里没有"两个中枢的%s + c 段背驰"，不画图。' % ('上涨' if a.kind == 'S1' else '下跌'))
        return
    rec = cands[min(len(cands), a.pick) - 1]
    out = a.out or os.path.join(a.img, 'topic_l25_%s_%s%s.png' % (a.code.replace('.', ''), a.freq,
                                                                  '' if a.kind == 'S1' else '_b1'))
    path, t, run, cp = figure_example(df, a.code, a.freq, rec, an, tr, out)
    print('\n例子：%s，冻结在 #%d；图：%s' % (rec, t, path))


if __name__ == '__main__':
    main()
