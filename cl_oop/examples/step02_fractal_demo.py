# -*- coding: utf-8 -*-
"""
Step 2 演示：分型。

    python examples/step02_fractal_demo.py                                  # 默认 002440.SZ 30 分钟，本地数据
    python examples/step02_fractal_demo.py --code 001317.SZ --freq D --start 0 --bars 200
    python examples/step02_fractal_demo.py --source tushare --code 002440.SZ --freq 30min

做三件事：
    1. 打印窗口里的分型（类型、顶/底价、所在原始K线、力度、是否含包含）；
    2. 画静态图到 docs/img/：上 = 原始K线 + 合并方框 + 分型标记，下 = 合并序列 + 方向箭头 + 分型；
    3. 重新生成算法回放页面 docs/html/缠论算法回放.html（换了股票、周期时写到 docs/html/缠论算法回放_<代码>_<周期>.html；见 build_replay.py；--no-replay 跳过）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, HERE)

from chanlun_oop import ChanAnalyzer  # noqa: E402
from chanlun_oop.data import LocalCsvSource, TushareSource  # noqa: E402
from chanlun_oop.viz.mpl_chart import ChanChart  # noqa: E402
from build_replay import build as build_replay  # noqa: E402


def figures(an, start, end, out_dir, tag):
    fs = [f for f in an.fractals if start <= f.raw_index <= end]
    c = ChanChart(an.raw_bars, start, end, freq=an.freq, rows=2, height=9.2, height_ratios=[1.25, 1],
                  title='%s %s  分型：窗口内 %d 个（顶 %d、底 %d），全部 %d 个' % (
                      an.symbol, an.freq, len(fs), sum(f.is_top for f in fs), sum(f.is_bottom for f in fs),
                      len(an.fractals)))
    ax = c.new_axes('上：原始K线 + 合并K线方框；▼ 顶分型（标在顶所在的原始K线上方），▲ 底分型')
    c.draw_raw(ax)
    c.draw_merged_boxes(ax, an.merged_bars)
    c.draw_fractals_raw(ax, fs)
    c.legend(ax, [('原始K线', dict(color=c.c['raw'], lw=5)),
                  ('合并K线·向上', dict(color=c.c['up'], lw=1.6)),
                  ('合并K线·向下', dict(color=c.c['down'], lw=1.6, ls=(0, (3, 2)))),
                  ('顶分型', dict(color=c.c['ink'], marker='v', ls='none', markersize=7)),
                  ('底分型', dict(color=c.c['ink'], marker='^', ls='none', markersize=7))], loc='lower right', ncol=3)
    ks = [m.index for m in an.merged_bars if m.raw_end >= start and m.raw_start <= end]
    ax2 = c.new_axes('下：合并序列（↑↓ = 相对前一根的方向）——分型正好落在方向转折处，顶、底交替出现')
    c.draw_merged_seq(ax2, an.merged_bars, ks[0], ks[-1], fractals=an.fractals, arrows=True)
    return c.save(os.path.join(out_dir, '%s_fractal.png' % tag))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='002440.SZ')
    ap.add_argument('--name', default=None, help='股票名称（只用于回放页面的标题），默认按代码查')
    ap.add_argument('--freq', default='30min')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--start', type=int, default=250)
    ap.add_argument('--bars', type=int, default=110)
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()

    src = TushareSource() if a.source == 'tushare' else LocalCsvSource()
    df = src.get_bars(a.code, a.freq)
    an, results = ChanAnalyzer(symbol=a.code, freq=a.freq), []
    an.on('bar', lambda x, r: results.append(r))
    an.feed_dataframe(df)
    print(an)

    start = min(max(0, a.start), max(0, len(an.raw_bars) - a.bars))
    end = start + a.bars - 1
    print('\n窗口内的分型：')
    for f in an.fractals:
        if start <= f.raw_index <= end:
            print('  %s  #%-5d %-7s 原始K线 #%-5d %s  力度:%s%s' % (
                f.type.label, f.index, f.price, f.raw_index, f.time, f.strength.label,
                '  含包含' if f.has_inclusion else ''))

    tag = 'step02_%s_%s' % (a.code.replace('.', ''), a.freq)
    print('\n静态图：', figures(an, start, end, a.img, tag))
    if a.replay:
        print('回放页面：', build_replay(code=a.code, freq=a.freq, name=a.name, source=a.source) + '#step2')


if __name__ == '__main__':
    main()
