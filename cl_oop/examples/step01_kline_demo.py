# -*- coding: utf-8 -*-
"""
Step 1 演示：K线包含处理。

    python examples/step01_kline_demo.py                                   # 默认 002440.SZ 30 分钟，本地数据
    python examples/step01_kline_demo.py --code 001317.SZ --freq 5min --start 300 --bars 120
    python examples/step01_kline_demo.py --source tushare --code 002440.SZ --freq 30min   # 用 tushare 现取

做三件事：
    1. 打印前若干根原始K线的处理过程（每根K线：有无包含、方向怎么定、合并成什么）；
    2. 画两张静态图到 docs/img/：原始K线 + 合并方框（看"谁并进了谁"）、合并后的序列；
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


def load(args):
    src = TushareSource() if args.source == 'tushare' else LocalCsvSource()
    return src.get_bars(args.code, args.freq, start=args.date_from or None, end=args.date_to or None)


def collect(df, symbol, freq):
    """跑一遍分析，同时记下每根原始K线的合并事件（回放页面要用）。"""
    an, events = ChanAnalyzer(symbol=symbol, freq=freq), []
    an.on('bar', lambda a, r: events.append(r))
    an.feed_dataframe(df)
    return an, events


def figures(an, start, end, out_dir, tag):
    c = ChanChart(an.raw_bars, start, end, freq=an.freq, rows=2, height=9.2, height_ratios=[1.25, 1],
                  title='%s %s  包含处理：原始K线 %d 根 → 合并K线 %d 根（窗口 %d–%d）' % (
                      an.symbol, an.freq, len(an.raw_bars), len(an.merged_bars), start, end))
    ax = c.new_axes('上：原始K线（灰，不分阴阳）与合并K线方框（红实线=向上、青虚线=向下；带底色=合并了多根）')
    c.draw_raw(ax)
    c.draw_merged_boxes(ax, an.merged_bars)
    c.legend(ax, [('原始K线', dict(color=c.c['raw'], lw=5)),
                  ('合并K线·向上', dict(color=c.c['up'], lw=1.6)),
                  ('合并K线·向下', dict(color=c.c['down'], lw=1.6, ls=(0, (3, 2))))], loc='lower right')
    ks = [m.index for m in an.merged_bars if m.raw_end >= start and m.raw_start <= end]
    ax2 = c.new_axes('下：合并后的序列（一根一格）——相邻两根的高点、低点总是同升（红空心）或同降（青实心），再无包含')
    c.draw_merged_seq(ax2, an.merged_bars, ks[0], ks[-1], arrows=True)
    return c.save(os.path.join(out_dir, '%s_merge.png' % tag))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--code', default='002440.SZ')
    ap.add_argument('--freq', default='30min')
    ap.add_argument('--name', default=None, help='股票名称（只用于回放页面的标题），默认按代码查')
    ap.add_argument('--source', default='local', choices=['local', 'tushare'])
    ap.add_argument('--date-from', default='')
    ap.add_argument('--date-to', default='')
    ap.add_argument('--start', type=int, default=250, help='图和回放窗口的起点（原始K线序号）')
    ap.add_argument('--bars', type=int, default=110, help='窗口里的原始K线根数')
    ap.add_argument('--trace', type=int, default=12, help='打印前多少根的处理过程')
    ap.add_argument('--img', default=os.path.join(PROJECT, 'docs', 'img'))
    ap.add_argument('--no-replay', dest='replay', action='store_false', help='不重新生成回放页面')
    a = ap.parse_args()

    df = load(a)
    an, events = collect(df, a.code, a.freq)
    print(an)
    print(an.summary())
    print('\n处理过程（前 %d 根）：' % a.trace)
    for r in events[:a.trace]:
        print('  ' + r.merge.explain())

    start = min(max(0, a.start), max(0, len(an.raw_bars) - a.bars))
    end = start + a.bars - 1
    tag = 'step01_%s_%s' % (a.code.replace('.', ''), a.freq)
    print('\n静态图：', figures(an, start, end, a.img, tag))
    if a.replay:
        path = build_replay(code=a.code, freq=a.freq, name=a.name, source=a.source, data_from=a.date_from or None,
                            data_to=a.date_to or None)
        print('回放页面：', path, '（Step 1 标签页；地址后加 #step2、#step3 打开分型、笔）')


if __name__ == '__main__':
    main()
