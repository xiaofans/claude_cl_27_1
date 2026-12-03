# -*- coding: utf-8 -*-
"""
Step 5 演示：中枢。

    python examples/step05_pivot_demo.py                                  # 默认 002440.SZ 5 分钟，本地数据
    python examples/step05_pivot_demo.py --code 001317.SZ --freq 1min
    python examples/step05_pivot_demo.py --source tushare --code 002440.SZ --freq 5min
    python examples/step05_pivot_demo.py --upto 12000                    # 只喂到第 12000 根K线，看那一刻的"当下"

做四件事：
    1. 打印"当下"的中枢：区间、震荡段数、Z 走势段的 GG / DD、离开段、第三类买卖点、与前一个中枢的关系、
       确认程度，以及最后一个中枢离结束还差什么；
    2. 静态图 docs/img/step05_<code>_<freq>_pivot.png：
         上 = 全部数据：原始K线 + 线段 + 中枢（方框 [ZD, ZG]：实线已确认、虚线已结束、点线延伸中），
              ▲▼ 第三类买卖点，框上标与前一个中枢的关系（↑ 上涨、↓ 下跌、扩 扩张）和 9 段升级（9+）；
         下 = 局部放大（默认最后 3 个中枢）：再加上笔、GG / DD、Z 走势段，以及第三类买卖点与 ZG / ZD 的比较线；
    3. 静态图 docs/img/step05_<code>_<freq>_quasi.png：同一段数据上，线段构成的中枢与笔构成的"类中枢"
       （ChanConfig.stroke_pivots；L64、L66 答疑：线段以下只有类中枢；L83：用笔构造中枢稳定性极差）；
    4. 重新生成算法回放页面 docs/html/缠论算法回放.html（换了股票、周期时写到 docs/html/缠论算法回放_<代码>_<周期>.html；见 build_replay.py；--no-replay 跳过）。
5 分钟线：以 5 分钟图为显微镜，线段构成的就是"5 分钟中枢"（L63）。级别名只是递归层次的名字，不等于K线周期（L33）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, HERE)

from chanlun_oop import ChanAnalyzer, ChanConfig  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402
from build_replay import build as build_replay  # noqa: E402


def analyze(df, code, freq, upto=None):
    an = ChanAnalyzer(ChanConfig(stroke_pivots=True), symbol=code, freq=freq)
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an


def pending(an):
    """最后一个中枢离结束还差什么（Pivot.pending）。"""
    if not an.pivots:
        return '还没有中枢：要三段连续、已完成的线段有重叠（现在 %d 段）。' % len(an.segments)
    return an.pivots[-1].pending()


def fix_ylim(ax, an, a, b, lo_pad=0.10, hi_pad=0.12):
    bars = an.raw_bars[a:b + 1]
    lo, hi = min(x.low for x in bars), max(x.high for x in bars)
    sp = hi - lo or 1
    ax.set_ylim(lo - sp * lo_pad, hi + sp * hi_pad)


def stroke_items(c, lw=1.2):
    return [('笔', dict(color=c.c['violet'], lw=lw))]


def segment_items(c, lw=2.4):
    return [('线段', dict(color=c.c['ink'], lw=lw))]


def zoom_start(an, n):
    P = an.pivots
    if len(P) >= n:
        return max(0, P[-n].start.raw_index - 60)
    return 0


def figure_now(an, start, out_dir, tag):
    P, S = an.pivots, an.segments
    n3 = sum(1 for p in P if p.third is not None and not p.third.is_candidate)
    rel = [p.relation.label for p in P[1:]]
    end = len(an.raw_bars) - 1
    c = ChanChart(an.raw_bars, 0, end, freq=an.freq, rows=2, height=11.5, height_ratios=[1, 1.2],
                  title='%s %s  中枢：截至原始K线 #%d 收盘，%d 段线段 → %d 个 %s（已确认 %d），第三类买卖点 %d 个；'
                        '前后中枢：上涨 %d、下跌 %d、扩张 %d' % (
                            an.symbol, an.freq, end, len(S), len(P), P[0].name if P else '中枢',
                            sum(p.is_confirmed for p in P), n3, rel.count('上涨'), rel.count('下跌'), rel.count('扩张')))
    ax = c.new_axes('全部数据：粗黑线 = 线段，蓝框 = 中枢区间 [ZD, ZG]（实线已确认 / 虚线已结束 / 点线延伸中）；'
                    '框上 ↑ ↓ 扩 = 与前一个中枢的关系（L20 中心定理二），9+ = 已有 9 段（L33）')
    c.draw_raw(ax)
    c.draw_segments_raw(ax, S, mark_case=False, mark_start=False, lw_scale=0.6)
    c.draw_pivots_raw(ax, P)
    c.legend(ax, segment_items(c, 2.0) + c.pivot_legend_items(), loc='upper left', ncol=6, handlelength=3.6)

    c.start = start
    c.end = end
    ax2 = c.new_axes('局部放大（原始K线 #%d–#%d）：加上笔（细紫线）、GG / DD（框外细虚线）、Z 走势段（半透明粗线）；'
                     '第三类买卖点旁的虚线是比较的边界（三买比 ZG，三卖比 ZD）' % (c.start, c.end))
    c.draw_raw(ax2)
    fix_ylim(ax2, an, c.start, c.end)
    c.draw_strokes_raw(ax2, [s for s in an.strokes if s.end.raw_index >= c.start], lw_scale=0.7)
    c.draw_segments_raw(ax2, [s for s in S if s.end.raw_index >= c.start], mark_case=False, fs=9.5)
    c.draw_pivots_raw(ax2, [p for p in P if p.end.raw_index >= c.start], gg_dd=True, z_marks=True, fs=9)
    c.legend(ax2, stroke_items(c) + c.segment_legend_items() + c.pivot_legend_items(z_marks=True, gg_dd=True)[3:5],
             loc='upper left', ncol=4, handlelength=3.6)
    return c.save(os.path.join(out_dir, '%s_pivot.png' % tag))


def figure_quasi(an, start, out_dir, tag):
    """同一窗口：线段构成的中枢（上）与笔构成的类中枢（下）。"""
    end = len(an.raw_bars) - 1
    P = [p for p in an.pivots if p.end.raw_index >= start]
    Q = [p for p in an.stroke_pivots if p.end.raw_index >= start]
    q3 = sum(1 for p in Q if p.third is not None and not p.third.is_candidate)
    c = ChanChart(an.raw_bars, start, end, freq=an.freq, rows=2, height=10.5,
                  title='%s %s  同一段走势（原始K线 #%d–#%d）：线段构成的中枢 %d 个，笔构成的类中枢 %d 个'
                        '（其中有第三类买卖点的 %d 个）' % (an.symbol, an.freq, start, end, len(P), len(Q), q3))
    ax = c.new_axes('线段构成的中枢（最低级别中枢，L63、L64 答疑）——默认')
    c.draw_raw(ax)
    fix_ylim(ax, an, start, end)
    c.draw_segments_raw(ax, [s for s in an.segments if s.end.raw_index >= start], mark_case=False, lw_scale=0.8)
    c.draw_pivots_raw(ax, P, fs=8.5)
    c.legend(ax, segment_items(c) + c.pivot_legend_items(), loc='upper left', ncol=6, handlelength=3.6)
    ax2 = c.new_axes('笔构成的类中枢（ChanConfig.stroke_pivots=True）：同样的规则喂笔。L64、L66 答疑：线段以下"严格说没有中枢"，'
                     '只有类中枢；L83：用笔构造中枢"稳定性极差"')
    c.draw_raw(ax2)
    fix_ylim(ax2, an, start, end)
    c.draw_strokes_raw(ax2, [s for s in an.strokes if s.end.raw_index >= start], lw_scale=0.8)
    c.draw_pivots_raw(ax2, Q, color=c.c['accent2'], fs=7.5)
    c.legend(ax2, stroke_items(c) + c.pivot_legend_items(color=c.c['accent2']), loc='upper left', ncol=6,
             handlelength=3.6)
    return c.save(os.path.join(out_dir, '%s_quasi.png' % tag))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='002440.SZ')
    ap.add_argument('--freq', default='5min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--upto', type=int, default=None, help='只喂到第几根原始K线（模拟当下），默认全部')
    ap.add_argument('--zoom', type=int, default=3, help='下图放大最后几个中枢')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()

    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    an = analyze(df, a.code, a.freq, a.upto)
    print(an)
    print('\n当下（原始K线 #%d 收盘）的中枢：' % (len(an.raw_bars) - 1))
    for p in an.pivots:
        print('  ' + p.explain())
    print('\n最后一个中枢离结束还差什么：\n  ' + pending(an))
    s = an.summary()
    print('\n汇总：中枢 %d 个（已确认 %d），第三类买卖点 %d 个；笔的类中枢 %d 个' % (
        s['pivots'], s['pivots_confirmed'], s['third_points'], s['stroke_pivots']))

    tag = 'step05_%s_%s' % (a.code.replace('.', ''), a.freq)
    z0 = zoom_start(an, a.zoom)
    print('\n静态图：', figure_now(an, z0, a.img, tag))
    print('静态图：', figure_quasi(an, zoom_start(an, 2), a.img, tag))
    if a.replay:
        print('回放页面：', build_replay(code=a.code, source=a.source, piv_freq=a.freq) + '#step5')


if __name__ == '__main__':
    main()
