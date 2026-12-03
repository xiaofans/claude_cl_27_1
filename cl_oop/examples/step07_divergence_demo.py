# -*- coding: utf-8 -*-
"""
Step 7 演示：背驰——中枢的离开 c 对同向的进入 b（趋势背驰、盘整背驰、区间套），当下跟踪与结局。

    python examples/step07_divergence_demo.py                              # 默认 600155.SH 5 分钟，本地数据
    python examples/step07_divergence_demo.py --code 300418.SZ --pick small
    python examples/step07_divergence_demo.py --code 688248.SH --record 10
    python examples/step07_divergence_demo.py --list                       # 只列出全部离开，不画图
    python examples/step07_divergence_demo.py --upto 12000                 # 只喂到第 12000 根K线，看那一刻的当下

做四件事：
    1. 逐根K线跑一遍（ChanAnalyzer 自动跟踪，没有未来函数），列出每一次中枢的离开：中枢、方向、c、种类（趋势背驰 /
       盘整背驰）、状态（什么时候进入背驰段、什么时候不成立）、区间套各层、结局；
    2. 汇总：状态、结局的计数，背驰段之后与不成立之后"延伸"的比例（背驰-转折定理的检验，L29 第2段）；
    3. 挑一条记录画 docs/img/step07_<代码>_<周期>_<种类>.png。图冻结在当下第一次认出 c 的最高（最低）点的那根K线
       （c 已经走到它最后的极值、那一点已是笔的端点，但还不知道它就是最后的极值；认不出时冻结在这次离开结束前的
       最后一根K线）——线段、中枢、比较都是那一刻能看到的，之后的走势画成淡色，看结局：
         上 = K线、线段、中枢 B（GG / DD 细虚线）、b 与 c（淡紫、淡橙）、c 里面的线段层与笔层、此前极值、结局；
         下 = 背驰用的 MACD（5 分钟图默认看 30 分钟，config.divergence_macd）与 b、c 的力度，B 期间黄白线回 0 轴；
       --pick 选例子：trend 趋势背驰段（默认）、range 盘整背驰段、small 中枢层不成立而里层是背驰段（L43 第8段）；
    4. 当下：数据最后一根K线收盘时最后一个中枢的离开（an.divergence）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.core.divergence import DivKind, DivOutcome, DivState, LAYER_LABEL  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402

DVB, DVC = '#6250d6', '#eb6834'            # b、c（与 docs/img/step07_*.png、回放页面相同）
ST = {DivState.WATCH: '还没创新高', DivState.CANDIDATE: '背驰段', DivState.DENIED: '不成立'}


def num(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def m3(x):
    return '%.3g' % x


def when(an, k):
    if k is None or k < 0 or k >= len(an.raw_bars):
        return '—'
    return str(an.raw_bars[k].time)[5:16]


def analyze(df, code, freq, upto=None):
    an = ChanAnalyzer(symbol=code, freq=freq)
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an


def state_word(cp):
    if cp is None:
        return '不可比'
    s = ST[cp.state]
    if cp.state is DivState.CANDIDATE:
        s += '（%s）' % ('两样都弱' if cp.grade == 2 else '只有黄白线弱' if cp.weaker[0] else '只有面积弱')
    return s


def layers_word(rec):
    return '、'.join('%s层%s' % (LAYER_LABEL[x.layer], ST[x.state]) for x in rec.nested) or '—'


def outcome_word(rec):
    if rec.outcome is None:
        return '—'
    w = rec.outcome.label
    if rec.outcome is DivOutcome.EXPANDED and rec.depth:
        w += '·' + {'gg': '只碰到%s' % ('GG' if rec.direction > 0 else 'DD'), 'zone': '回到区间',
                    'through': '穿过'}[rec.depth]
    return w + ('' if rec.final else '（还会变）')


# ============================================================================ 列表
def print_all(an):
    print('背驰用的 MACD：中枢层、线段层 %s；笔层 %s' % (an.div_macd.label, an.macd.label))
    print('\n中枢的离开（#记录 中枢 方向 c · 种类 · 结束时的状态 · 进入背驰段 / 不成立的K线 · 里层 · 结局）：')
    for r in an.divergences:
        cp = r.last
        at = []
        for k in ('candidate', 'denied'):
            if k in r.states_at:
                at.append('%s #%d' % ('背驰段' if k == 'candidate' else '不成立', r.states_at[k]))
        print('  #%-3d 中枢 #%-3d %s  c %s→%s（%s）· %s · %s · %s · 里层 %s · %s' % (
            r.index, r.pivot.index, '↑' if r.direction > 0 else '↓', num(r.c.start.price), num(r.c.end.price),
            when(an, r.c.end.raw_index), cp.kind.label if cp is not None else '—', state_word(cp),
            '，'.join(at) or '—', layers_word(r), outcome_word(r)))
    comp = [r for r in an.divergences if r.comparable]
    print('\n汇总：%d 次离开，可比 %d；结束时 还没创新高 %d / 背驰段 %d / 不成立 %d；出现过背驰段 %d，其中趋势背驰段 %d' % (
        len(an.divergences), len(comp), sum(r.state is DivState.WATCH for r in comp),
        sum(r.state is DivState.CANDIDATE for r in comp), sum(r.state is DivState.DENIED for r in comp),
        sum(r.was_candidate for r in comp), sum(('trend', 'candidate') in r.kinds for r in comp)))
    for st in (DivState.CANDIDATE, DivState.DENIED):
        rs = [r for r in comp if r.state is st and r.outcome not in (None, DivOutcome.REVISED)]
        ext = sum(r.outcome is DivOutcome.EXTENDED for r in rs)
        if rs:
            print('  结束时是%s的 %d 次：之后延伸 %d（%.0f%%）' % (ST[st], len(rs), ext, 100.0 * ext / len(rs)))


def candidates(an, pick):
    """可以画的例子，按"结局已定、里层也是背驰段、两样都弱"排序。"""
    R = [r for r in an.divergences if r.comparable and r.outcome not in (None, DivOutcome.REVISED)]

    def inner(r):
        return sum(1 for x in r.nested if x.is_candidate)
    if pick == 'trend':
        rs = [r for r in R if ('trend', 'candidate') in r.kinds and r.state is DivState.CANDIDATE]
    elif pick == 'range':
        rs = [r for r in R if r.state is DivState.CANDIDATE and r.kind is DivKind.RANGE]
    else:                                                  # 中枢层不成立、里层是背驰段（小级别的背驰，L43 第8段）
        rs = [r for r in R if r.state is DivState.DENIED and inner(r)]
    def plain(r):                                          # b 在 B 之外（不是 L23 答疑25 拆出来的第一段）、B 不到 9 段
        return r.last.b.stop <= r.pivot.first and not r.last.upgraded

    def turned(r):                                         # 其后回到了 B 的区间或穿过（转折看得清楚）
        return r.outcome is DivOutcome.RETURNED or (r.outcome is DivOutcome.EXPANDED and r.depth != 'gg')
    return sorted(rs, key=lambda r: (r.final, plain(r), inner(r), turned(r), r.last.grade, -r.index), reverse=True)


# ============================================================================ 图
def frozen_record(an, rec):
    for r in an.divergences:
        if (r.pivot.index, r.start.raw_index, r.direction) == (rec.pivot.index, rec.start.raw_index, rec.direction):
            return r
    return None


def leg_line(ax, leg, col, text, lw=9, alpha=0.3, dx=0, dy=0, fs=12, surface='#fcfcfb'):
    ax.plot([leg.start.raw_index, leg.end.raw_index], [leg.start.price, leg.end.price], color=col, lw=lw,
            alpha=alpha, solid_capstyle='round', zorder=5)
    if text:
        x = (leg.start.raw_index + leg.end.raw_index) / 2
        y = (leg.start.price + leg.end.price) / 2
        ax.annotate(text, (x, y), xytext=(dx, dy), textcoords='offset points', ha='center', va='center', fontsize=fs,
                    color=col, fontweight='bold', style='italic', zorder=11,
                    bbox=dict(boxstyle='round,pad=0.12', facecolor=surface, edgecolor='none', alpha=0.85))


def macd_name(label):
    return label.split('·')[-1].strip() if '·' in label else 'K线图'


def freeze(full, rec):
    """逐根K线重跑，停在第一次"认出" c 的终点的那根K线：这次离开的 c 已经走到它最后的最高（最低）点，而且这一点已经是
    笔的端点（分型出现了）——当下能看到的最早时刻，还不知道它就是最后的极值。返回 (分析器, 那一刻的记录, K线序号)。
    一直认不出（例如 c 在笔还没成立时就结束了）时，停在这次离开结束前的最后一根K线。"""
    an = ChanAnalyzer(full.config, full.symbol, full.freq)
    stop = rec.closed_at - 1 if rec.closed_at is not None else len(full.raw_bars) - 1
    key = (rec.pivot.index, rec.start.raw_index, rec.direction)
    end = (rec.c.end.raw_index, rec.c.end.price)
    for raw in full.raw_bars[:stop + 1]:
        an.feed(raw)
        cur = an.divergence_tracker.current
        if cur is not None and (cur.pivot.index, cur.start.raw_index, cur.direction) == key and \
                (cur.c.end.raw_index, cur.c.end.price) == end and cur.last is not None:
            return an, cur, raw.index
    return an, frozen_record(an, rec), stop


def figure_record(df, code, freq, rec, full, out):
    """把一次离开（rec：全量跑出来的 DivergenceRecord）画出来，冻结在当下第一次认出 c 的终点的那根K线（freeze）。"""
    an, r, t = freeze(full, rec)
    if r is None or r.last is None:
        raise SystemExit('冻结在 #%d 时找不到这次离开（%s）' % (t, rec))
    cp, B, d = r.last, an.pivots[rec.pivot.index], rec.direction
    up = d > 0
    Q = rec.successor
    first = min(cp.b.start.raw_index, B.start.raw_index)
    span = t - first
    x0 = max(0, first - int(span * 0.08))
    x1 = t + int(span * 0.6)                                 # 之后再画 0.6 倍：看结局（其后的中枢太长时画到边上为止）
    if Q is not None and Q.end.raw_index < x1 + span * 0.2:
        x1 = max(x1, Q.end.raw_index + int(span * 0.05))
    x1 = min(len(full.raw_bars) - 1, x1)
    kind = '趋势背驰' if cp.kind is DivKind.TREND else '盘整背驰'
    title = ('%s %s：中枢 #%d 的一次%s离开（记录 #%d）——当下是%s · %s；结局：%s\n冻结在 #%d（%s）收盘，当下第一次认出 c 的%s点：'
             '线段、中枢、比较都是那一刻能看到的，之后的走势画成淡色' % (
                 code, freq, B.index, '向上' if up else '向下', rec.index, kind, state_word(cp), outcome_word(rec), t,
                 when(full, t), '最高' if up else '最低'))
    c = ChanChart(full.raw_bars, x0, x1, freq=freq, rows=2, height=12.4, width=15.5, height_ratios=[2.3, 1.2],
                  title=title)
    S = c.c['surface']
    ax = c.new_axes('K线（灰）、线段（粗黑）、中枢（蓝框 [ZD, ZG]，B 带 GG / DD 细虚线）；淡紫 = b、淡橙 = c，细一点的是 c 里面的'
                    '线段层、笔层；虚线 = c 要超过的此前%s' % ('最高' if up else '最低'))
    c.draw_raw(ax, upto=t)
    bars = full.raw_bars[x0:x1 + 1]
    lo, hi = min(b.low for b in bars), max(b.high for b in bars)
    sp = hi - lo
    ax.set_ylim(lo - sp * 0.2, hi + sp * 0.16)
    segs = [x for x in an.segments if x.end.raw_index >= x0 and x.start.raw_index <= x1]
    c.draw_segments_raw(ax, segs, mark_case=False, mark_start=False, lw_scale=0.8)
    piv = [p for p in an.pivots if p.end.raw_index >= x0 and p.start.raw_index <= x1]
    c.draw_pivots_raw(ax, [p for p in piv if p.index != B.index], third=False, labels=False, alpha=0.05,
                      color=c.c['muted'])
    c.draw_pivots_raw(ax, [B], third=True, labels=False, gg_dd=True, alpha=0.14)
    ax.annotate('B', (B.start.raw_index, B.zg), xytext=(3, 4), textcoords='offset points', ha='left', va='bottom',
                fontsize=17, color=c.c['accent'], fontweight='bold', zorder=11)
    ax.annotate('#%d [%s, %s]' % (B.index, num(B.zd), num(B.zg)), (B.end.raw_index, B.zd if up else B.zg),
                xytext=(-2, -4 if up else 4), textcoords='offset points', ha='right', va='top' if up else 'bottom',
                fontsize=8.2, color=c.c['accent'], zorder=11)
    if Q is not None:                                       # 其后的中枢（全量结果）：淡色虚框
        from matplotlib.patches import Rectangle
        qe = min(Q.end.raw_index, x1)
        ax.add_patch(Rectangle((Q.start.raw_index, Q.zd), qe - Q.start.raw_index, Q.zg - Q.zd,
                               facecolor='none', edgecolor=c.c['accent'], lw=1.3, ls=(0, (4, 3)), alpha=0.7, zorder=4))
        ax.annotate('其后的中枢 #%d' % Q.index, ((Q.start.raw_index + qe) / 2, Q.zd if up else Q.zg),
                    xytext=(0, -4 if up else 4), textcoords='offset points', ha='center', va='top' if up else 'bottom',
                    fontsize=8.2, color=c.c['accent'], alpha=0.85, zorder=11)
    leg_line(ax, cp.b, DVB, 'b', dx=-12 * d, dy=10, surface=S)
    leg_line(ax, cp.c, DVC, 'c', dx=-14 * d, dy=12, surface=S)
    for x in r.nested:
        lw, al = (5.5, 0.55) if x.layer == 1 else (3.0, 0.9)
        nm = ('$b_%d$' % (x.layer + 1), '$c_%d$' % (x.layer + 1))     # 下标 = 第几层（与回放页面相同）
        leg_line(ax, x.b, DVB, nm[0], lw=lw, alpha=al, dx=-10 * d, dy=8, fs=12, surface=S)
        leg_line(ax, x.c, DVC, nm[1], lw=lw, alpha=al, dx=12, dy=-10 * d, fs=12, surface=S)
    xb = cp.b.end.raw_index
    ax.plot([xb, cp.c.end.raw_index + (x1 - x0) * 0.02], [cp.before, cp.before], color=c.c['ink2'], lw=1.0,
            ls=(0, (4, 3)), zorder=6)
    ax.annotate('此前%s %s' % ('最高' if up else '最低', num(cp.before)),
                (cp.c.end.raw_index + (x1 - x0) * 0.02, cp.before), xytext=(3, 0), textcoords='offset points',
                ha='left', va='center', fontsize=8.4, color=c.c['ink2'], zorder=11,
                bbox=dict(boxstyle='round,pad=0.15', facecolor=S, edgecolor='none', alpha=0.85))
    # 判断
    rows = ['%s · %s' % (cp.kind.label, state_word(cp))]
    if cp.kind is DivKind.TREND:
        rows.append('%s趋势、B 是最后一个中枢 ✓　c 含 B 的第三类%s点 ✓　创%s ✓　B 期间黄白线回 0 轴 ✓' % (
            '上涨' if up else '下跌', '买' if up else '卖', '新高' if up else '新低'))
    else:
        rows.append(cp.kind_text().replace('盘整背驰的比法：', '按盘整背驰比：'))
    rows.append(cp.verdict_text().split('：', 1)[0] if cp.state is not DivState.WATCH else cp.verdict_text())
    for x in r.nested:
        rows.append('%s层（%s MACD）：%s %s→%s 对 %s→%s · %s' % (
            LAYER_LABEL[x.layer], macd_name(x.macd), x.c.unit, num(x.c.start.price), num(x.c.end.price),
            num(x.b.start.price), num(x.b.end.price), state_word(x)))
    if cp.state is DivState.DENIED and any(x.is_candidate for x in r.nested):
        rows.append('中枢层不成立、里层是背驰段：小级别的背驰（L43 第8段"背驰段最终不成立，但却出现一个1分钟级别的背驰"）')
    wrap = []
    for s in rows:
        while len(s) > 58:
            k = max(s.rfind('，', 0, 58), s.rfind('；', 0, 58), s.rfind('　', 0, 58))
            k = k + 1 if k > 20 else 58
            wrap.append(s[:k])
            s = '    ' + s[k:]
        wrap.append(s)
    col = {DivState.CANDIDATE: DVC, DivState.DENIED: c.c['down'], DivState.WATCH: c.c['ink2']}[cp.state]
    ax.text(0.01, 0.985 if up else 0.03, '\n'.join(wrap), transform=ax.transAxes, fontsize=8.6,
            color=c.c['ink'], va='top' if up else 'bottom', ha='left', linespacing=1.5, zorder=13,
            bbox=dict(boxstyle='round,pad=0.45', facecolor=S, edgecolor=col, lw=1.4, alpha=0.95))
    # 结局
    if rec.outcome is not None:
        tx = rec.outcome_text()
        if len(tx) > 46:
            k = tx.find('（')
            tx = tx[:k] + '\n' + tx[k:] if 0 < k else tx
        target = (min(Q.start.raw_index + (Q.end.raw_index - Q.start.raw_index) // 2, x1 - (x1 - x0) // 20),
                  (Q.zd + Q.zg) / 2) if Q is not None else (min(x1, t + 1), B.zg if up else B.zd)
        ax.annotate('之后（淡色）的结局：' + tx, target, xytext=(0.99, 0.03 if up else 0.97), textcoords='axes fraction',
                    ha='right', va='bottom' if up else 'top', fontsize=8.6, color=c.c['ink2'], zorder=13,
                    bbox=dict(boxstyle='round,pad=0.35', facecolor=S, edgecolor=c.c['grid'], alpha=0.95),
                    arrowprops=dict(arrowstyle='-|>', color=c.c['muted'], lw=1.0))
    ax.axvline(t, color=c.c['accent2'], lw=1.1, ls=(0, (4, 3)), zorder=3)
    ax.annotate('当下 #%d（%s）' % (t, when(full, t)), (t, ax.get_ylim()[1 if up else 0]), xytext=(4, -4 if up else 4),
                textcoords='offset points', fontsize=8.5, color=c.c['accent2'], va='top' if up else 'bottom', zorder=12,
                bbox=dict(boxstyle='round,pad=0.12', facecolor=S, edgecolor='none', alpha=0.8))

    # ---------------------------------------------------------------- MACD
    m = an.div_macd
    ax2 = c.new_axes('%s：b、c 两段比力度——黄白线（DIF %s）、%s面积、最长%s（✓ = c 弱于 b；一样弱就是背驰段，L27 第3段）'
                     % (m.label, '最高' if up else '最低', '红柱' if up else '绿柱', '红柱' if up else '绿柱'))
    c.draw_macd(ax2, m, upto=t, later=full.div_macd)
    ylo, yhi = ax2.get_ylim()
    fb, fc = cp.fb, cp.fc
    for leg, col_, f in ((cp.b, DVB, fb), (cp.c, DVC, fc)):
        ax2.axvspan(leg.start.raw_index, leg.end.raw_index, color=col_, alpha=0.1, zorder=1, lw=0)
    ax2.plot([fb.dif_at, fc.dif_at], [fb.dif, fc.dif], color=DVC, lw=1.4, ls=(0, (4, 2)), zorder=6, marker='o',
             markersize=5)
    ok = ['✓' if k else '×' for k in cp.weaker]
    for leg, col_, text, lv in ((cp.b, DVB, 'b：黄白线 %s · 面积 %s · 最长 %s' % (m3(fb.dif), m3(fb.area), m3(fb.height)), 0),
                                (cp.c, DVC, 'c：黄白线 %s %s · 面积 %s %s · 最长 %s %s' % (
                                    m3(fc.dif), ok[0], m3(fc.area), ok[1], m3(fc.height), ok[2]), 1)):
        y = ylo + (yhi - ylo) * ((0.95 - 0.13 * lv) if up else (0.05 + 0.13 * lv))
        xm = (leg.start.raw_index + leg.end.raw_index) / 2
        xm = min(max(xm, x0 + (x1 - x0) * 0.16), x1 - (x1 - x0) * 0.16)
        ax2.annotate(text, (xm, y), ha='center', va='center', fontsize=8.6, color=col_, fontweight='bold', zorder=7,
                     bbox=dict(boxstyle='round,pad=0.2', facecolor=S, edgecolor='none', alpha=0.9))
    if cp.zero is not None and cp.zero_at is not None:
        z0 = cp.b.end.raw_index if cp.b.stop > B.first else B.start.raw_index
        ax2.axvspan(z0, B.end.raw_index, color=c.c['accent'], alpha=0.06, zorder=1, lw=0)
        right = (cp.zero_at - x0) > (x1 - x0) * 0.55
        ax2.annotate('B：DIF %s %s %s 0.3×%s %s（L24 第6段）' % (
            '最低' if up else '最高', m3(cp.zero), '≤' if up else '≥', m3(fb.dif), '✓' if cp.zero_ok else '×'),
            (cp.zero_at, cp.zero), xytext=(-16 if right else 16, -16 * d), textcoords='offset points',
            ha='right' if right else 'left', va='center', fontsize=8.4, color=c.c['accent'], zorder=8,
            bbox=dict(boxstyle='round,pad=0.18', facecolor=S, edgecolor='none', alpha=0.85),
            arrowprops=dict(arrowstyle='-|>', color=c.c['accent'], lw=0.9))
    for x in r.nested:                                       # 线段层（同一个 MACD）画横条；笔层用K线图的 MACD，只列数字
        if x.layer != 1:
            continue
        y = ylo + (yhi - ylo) * (0.68 if up else 0.32)
        for leg, col_, nm in ((x.b, DVB, '$b_2$'), (x.c, DVC, '$c_2$')):
            ax2.plot([leg.start.raw_index, leg.end.raw_index], [y, y], color=col_, lw=4.5, alpha=0.7, zorder=5,
                     solid_capstyle='butt')
            ax2.annotate(nm, (leg.start.raw_index, y), xytext=(-3, 0), textcoords='offset points', ha='right',
                         va='center', fontsize=10, color=col_, zorder=6)
    ax2.axvline(t, color=c.c['accent2'], lw=1.1, ls=(0, (4, 3)), zorder=3)
    c.legend(ax2, c.macd_legend_items() + [('b、c 的黄白线极值', dict(color=DVC, lw=1.4, ls=(0, (4, 2)), marker='o',
                                                                    markersize=5))],
             loc='lower right' if up else 'upper right', ncol=2)
    return c.save(out), t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='600155.SH')
    ap.add_argument('--freq', default='5min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根原始K线（模拟当下），默认全部')
    ap.add_argument('--pick', default='trend', choices=['trend', 'range', 'small'],
                    help='trend 趋势背驰段（默认）/ range 盘整背驰段 / small 中枢层不成立、里层是背驰段（L43 第8段）')
    ap.add_argument('--nth', type=int, default=1, help='画第几个例子（按质量排序）')
    ap.add_argument('--record', type=int, default=None, help='直接画第几条记录（an.divergences 的序号）')
    ap.add_argument('--list', action='store_true', help='只列出，不画图')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    an = analyze(df, a.code, a.freq, a.upto)
    print(an)
    print_all(an)
    print('\n当下（#%d 收盘）：' % (len(an.raw_bars) - 1))
    lv = an.divergence
    if lv is None:
        print('  最后一个中枢还没有离开段（或者还没有中枢）')
    else:
        print('  ' + (lv.comparison.explain() if lv.comparison is not None else lv.reason))
        for x in lv.nested:
            print('    · ' + x.explain())
    if a.list:
        return
    if a.record is not None:
        rec = an.divergences[a.record]
    else:
        cands = candidates(an, a.pick)
        if not cands:
            print('\n这段数据里没有合适的例子（--pick %s），不画图。' % a.pick)
            return
        rec = cands[min(len(cands), a.nth) - 1]
    tag = {'trend': 'trend', 'range': 'range', 'small': 'small'}[a.pick] if a.record is None else 'r%d' % rec.index
    out = a.out or os.path.join(a.img, 'step07_%s_%s_%s.png' % (a.code.replace('.', ''), a.freq, tag))
    path, t = figure_record(df, a.code, a.freq, rec, an, out)
    print('\n例子：%s，冻结在 #%d；图：%s' % (rec, t, path))


if __name__ == '__main__':
    main()
