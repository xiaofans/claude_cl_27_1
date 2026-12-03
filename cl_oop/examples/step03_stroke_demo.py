# -*- coding: utf-8 -*-
"""
Step 3 演示：笔。

    python examples/step03_stroke_demo.py                                   # 默认 002440.SZ 30 分钟，本地数据
    python examples/step03_stroke_demo.py --mode new                        # 新笔
    python examples/step03_stroke_demo.py --code 001317.SZ --freq 5min --start 16290 --bars 160
    python examples/step03_stroke_demo.py --source tushare --code 002440.SZ --freq 30min

做四件事：
    1. 打印"当下"（窗口最后一根K线收盘时）的笔：方向、端点、合并K线根数、状态，以及窗口里每个分型的处理结果；
    2. 静态图 docs/img/step03_<code>_<freq>_stroke.png：
         上 = 原始K线 + 笔（实线已确认、虚线已结束、点线进行中）+ 分型（端点 ▼▲、不采用 ×）+ L91 笔状态色带；
         下 = 合并K线序列上的同一批笔，标出两个端点中间K线的序号差（旧笔 ≥ 4）；
    3. 静态图 docs/img/step03_<code>_<freq>_old_vs_new.png：同一窗口，旧笔与新笔叠在一起（全部数据算完之后的结果）；
    4. 重新生成算法回放页面 docs/html/缠论算法回放.html（换了股票、周期时写到 docs/html/缠论算法回放_<代码>_<周期>.html；见 build_replay.py；--no-replay 跳过）。

"当下"的意思：只把数据喂到窗口最后一根K线为止，图上就是那一刻程序知道的全部——
最后一笔还在进行，前面一两笔可能只是"已结束"而没有"已确认"（见 docs/step03 第5节）。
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


def analyze(df, mode, code, freq, upto=None):
    """upto：只喂到第 upto 根原始K线（含），模拟当下。返回 (analyzer, 每根K线的 UpdateResult)。"""
    an, results = ChanAnalyzer(ChanConfig(stroke_mode=mode), symbol=code, freq=freq), []
    an.on('bar', lambda a, r: results.append(r))
    an.feed_dataframe(df if upto is None else df.iloc[:upto + 1])
    return an, results


def stroke_legend(c):
    v = c.c['violet']
    return [('笔·已确认', dict(color=v, lw=2.0)), ('笔·已结束', dict(color=v, lw=1.9, ls=(0, (6, 3)))),
            ('笔·进行中', dict(color=v, lw=1.9, ls=(0, (1.2, 3)))),
            ('笔的端点', dict(color=c.c['ink'], marker='v', ls='none', markersize=7)),
            ('没有采用的分型', dict(color=c.c['muted'], marker='x', ls='none', markersize=5, markeredgewidth=1.1))]


def state_legend(c):
    return [('(1,1) 向上笔延伸中', dict(color=c.c['up'], lw=7)),
            ('(1,0) 向上笔·顶分型构造中', dict(color=c.c['up'], lw=7, alpha=0.32)),
            ('(-1,1) 向下笔延伸中', dict(color=c.c['down'], lw=7)),
            ('(-1,0) 向下笔·底分型构造中', dict(color=c.c['down'], lw=7, alpha=0.32))]


def figure_now(an, start, end, out_dir, tag):
    """当下的笔：上 = 原始K线坐标，下 = 合并K线坐标。"""
    S = [s for s in an.strokes if s.end.raw_index >= start and s.start.raw_index <= end]
    ends = {id(f) for f in an.stroke_builder.endpoints}
    st = an.stroke_state
    c = ChanChart(an.raw_bars, start, end, freq=an.freq, rows=2, height=10.4, height_ratios=[1.35, 1],
                  title='%s %s  笔（%s）：截至原始K线 #%d 收盘，共 %d 笔（窗口内 %d 笔）；当下笔状态 %s %s' % (
                      an.symbol, an.freq, an.config.stroke_mode.label, end, len(an.strokes), len(S),
                      st.code if st else '-', st.label if st else ''))
    ax = c.new_axes('上：原始K线 + 笔；▼▲ 笔的端点，× 没有被采用的分型（L69 第2段"打X"）；下方色带：L91 笔状态')
    c.draw_raw(ax)
    c.draw_strokes_raw(ax, S)
    c.draw_fractal_marks(ax, an.fractals, ends)
    lg = c.legend(ax, stroke_legend(c), loc='lower left', ncol=1)
    ax.add_artist(lg)
    c.legend(ax, state_legend(c), loc='lower right', ncol=1)
    c.add_state_band(ax, an.stroke_builder.tracker.log, len(an.raw_bars) - 1)

    ks = [m.index for m in an.merged_bars if m.raw_end >= start and m.raw_start <= end]
    ax2 = c.new_axes('下：合并K线序列上的同一批笔；数字 = 两个端点中间K线的序号差（旧笔要求 ≥ 4：中间至少一根独立K线）')
    c.draw_merged_seq(ax2, an.merged_bars, ks[0], ks[-1])
    c.draw_strokes_merged(ax2, S, ks[0], ks[-1])
    c.draw_fractal_marks(ax2, an.fractals, ends, merged=True, k0=ks[0], k1=ks[-1])
    for s in S:
        if s.start.index >= ks[0] and s.end.index <= ks[-1]:
            x, y = (s.start.index + s.end.index) / 2, (s.start.price + s.end.price) / 2
            ax2.annotate(str(s.gap), (x, y), xytext=(8, 0), textcoords='offset points', fontsize=8.5,
                         color=c.c['violet'], va='center', fontweight='bold', zorder=8,
                         bbox=dict(boxstyle='round,pad=0.18', fc=c.c['surface'], ec='none', alpha=0.9))
    return c.save(os.path.join(out_dir, '%s_stroke.png' % tag))


def figure_old_vs_new(old, new, start, end, out_dir, tag):
    """同一窗口的旧笔与新笔（全部数据算完后的结果）。"""
    So = [s for s in old.strokes if s.end.raw_index >= start and s.start.raw_index <= end]
    Sn = [s for s in new.strokes if s.end.raw_index >= start and s.start.raw_index <= end]
    c = ChanChart(old.raw_bars, start, end, freq=old.freq, height=6.4,
                  title='%s %s  旧笔与新笔：窗口内旧笔 %d 笔、新笔 %d 笔；全部数据旧笔 %d 笔、新笔 %d 笔' % (
                      old.symbol, old.freq, len(So), len(Sn), len(old.strokes), len(new.strokes)))
    ax = c.new_axes('全部数据算完后的结果。紫色粗线 = 旧笔（L62、L77：中间至少一根独立合并K线）；'
                    '橙色细线 = 新笔（2007-09-18：不共用K线 + 极值K线之间 ≥ 3 根原始K线）')
    c.draw_raw(ax)
    c.draw_strokes_raw(ax, So, with_status=False, lw_scale=2.0, color=c.c['violet'])
    c.draw_strokes_raw(ax, Sn, with_status=False, lw_scale=0.8, color=c.c['accent2'])
    lo, hi = ax.get_ylim()
    off = (hi - lo) * 0.03
    for f in {id(x): x for x in [s.start for s in Sn] + [s.end for s in Sn]}.values():
        if start <= f.raw_index <= end:
            ax.plot([f.raw_index], [f.price + (off if f.is_top else -off)], marker='v' if f.is_top else '^',
                    markersize=5.5, color=c.c['accent2'], zorder=7)
    for f in {id(x): x for x in [s.start for s in So] + [s.end for s in So]}.values():
        if start <= f.raw_index <= end:
            ax.plot([f.raw_index], [f.price + (2 * off if f.is_top else -2 * off)], marker='v' if f.is_top else '^',
                    markersize=7, color=c.c['violet'], zorder=7)
    c.legend(ax, [('旧笔', dict(color=c.c['violet'], lw=4.0)), ('新笔', dict(color=c.c['accent2'], lw=1.6))],
             loc='lower right')
    return c.save(os.path.join(out_dir, '%s_old_vs_new.png' % tag))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='002440.SZ')
    ap.add_argument('--name', default=None, help='股票名称（只用于回放页面的标题），默认按代码查')
    ap.add_argument('--freq', default='30min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--mode', default='old', choices=['old', 'new'], help='旧笔 / 新笔（第一张图用）')
    ap.add_argument('--start', type=int, default=230)
    ap.add_argument('--bars', type=int, default=171)
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()

    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    start = min(max(0, a.start), max(0, len(df) - a.bars))
    end = start + a.bars - 1

    now, results = analyze(df, a.mode, a.code, a.freq, upto=end)
    print(now)
    print('\n当下（原始K线 #%d 收盘）的笔：' % end)
    for s in now.strokes:
        if s.end.raw_index >= start:
            print('  ' + s.explain())
    st = now.stroke_state
    print('  当下笔状态：%s %s' % (st.code, st.label) if st else '  还没有笔')
    print('\n窗口里每个分型的处理：')
    for r in results:
        if r.stroke is not None and start <= r.stroke.fractal.raw_index <= end:
            print('  [K线 #%d] %s' % (r.raw.index, r.stroke.explain()))
    c = now.stroke_builder.counts
    print('\n全部 %d 个分型：%s' % (sum(c[x.value] for x in __import__('chanlun_oop').StrokeAction),
                                 ', '.join('%s %d' % (k, v) for k, v in sorted(c.items()))))

    tag = 'step03_%s_%s' % (a.code.replace('.', ''), a.freq)
    print('\n静态图：', figure_now(now, start, end, a.img, tag))
    old, _ = analyze(df, 'old', a.code, a.freq)
    new, _ = analyze(df, 'new', a.code, a.freq)
    print('静态图：', figure_old_vs_new(old, new, start, end + 15, a.img, tag))
    if a.replay:
        print('回放页面：', build_replay(code=a.code, freq=a.freq, name=a.name, source=a.source) + '#step3')


if __name__ == '__main__':
    main()
