# -*- coding: utf-8 -*-
"""
生成算法回放页面：一个单独的 HTML 文件，所有步骤共用，每步一个标签页，双击就能在浏览器里打开。

页面是一份"录像"：脚本把引擎逐根处理K线时的每一步记录下来，写进页面；浏览器里只是播放（上一步、下一步、
自动播放、跳到下一次变化），不取数、也不计算。换股票、换周期、看最新的数据，就重新运行一次，几秒钟。

    python examples/build_replay.py                                     # 默认 002440.SZ 30 分钟（文档用的那一份）
    python examples/build_replay.py --code 600036.SH                    # 本地数据：clfree/cl_testdata 里有的股票
    python examples/build_replay.py --code 600519.SH --source tushare   # 任意 A 股：用 tushare 现取
    python examples/build_replay.py --code 600036.SH --start 2026-09-01 --end 2026-09-30   # 按日期选窗口
    python examples/build_replay.py --code 600036.SH --start -170       # 最后 170 根
    python examples/build_replay.py --code 600036.SH --freq 5min --piv-freq 1min          # 换周期
    python examples/build_replay.py --code 600036.SH --ml-start 2026-06-01 --ml-end 2026-06-12   # Step 9 的窗口
    python examples/build_replay.py --code 300308.SZ --bt B3+x@30min        # Step 10 重放哪个程式（'' 不生成）

窗口参数（--start / --end，--seg-start / --seg-end，--piv-start / --piv-end，--ml-start / --ml-end）有三种写法：
    · 原始K线序号，例如 230；
    · 负数，从最后一根往前数，-1 是最后一根；
    · 日期 YYYY-MM-DD 或 YYYYMMDD（也可以带时分 "2026-09-01 10:30"）：起点取这个时刻及以后的第一根，
      终点取这个时刻及以前的最后一根（只给日期时包含这一天）。
只给起点时终点往后数一个默认长度，只给终点时起点往前数。

    Step 1–3（包含处理、分型、笔）：默认窗口 171 根原始K线。150–200 根比较合适：太短看不到几笔，太长K线太细。
    Step 4（线段）：另一个更长的窗口，默认 1051 根。要包含几段线段，才看得出特征序列、两种情况和"暂定的结束被推翻"。
    Step 5（中枢）：同一只股票另一个周期（--piv-freq，默认 5 分钟线）的全部数据（或 --piv-start / --piv-end）。
                    中枢要几十段线段才看得出来，30 分钟线的数据往往只有十几段。--piv-freq '' 不生成这一页。
    Step 6（走势类型）、Step 7（背驰）、Step 8（买卖点）、专题 L25：与 Step 5 同一份数据。
    Step 9（级别递归）：同一只股票的 1 分钟K线（--ml-freqs 的第一个周期，默认 1min），只在它上面画线段，往上递归出
                    5 分钟、30 分钟、日线级别；默认全部数据，--ml-start / --ml-end 自己定，--ml-freqs '' 不生成。多十几秒。
    Step 11（同级别分解）：Step 9 那一遍里递归出的 5 分钟级别（单位是 1 分钟走势类型的连接）。
    Step 10（回测）：同一份 1 分钟数据、同样递归出的级别跑一遍回测（--bt，默认 B3@5分钟：5 分钟级别第一个中枢的第三类
                    买点，E1–E4 出场），每一步是程式的一个决定；同一遍里另跑几个程式与买入持有做对照。再多十几秒。
默认股票（002440.SZ 30 分钟、本地数据）的窗口是文档里用的 #230–#400 和 #100–#1150；其余股票默认取最近的一段。
不给 --out 时，默认股票写到 docs/html/缠论算法回放.html（文档链接的那一份），
其余写到 docs/html/缠论算法回放_<代码>_<周期>.html，不会覆盖文档那一份。
地址后加 #step2 … #step11、#l25 直接打开对应标签页。
想在页面里直接输入代码看结果，用本地服务：python examples/replay_server.py（见 chanlun_oop/viz/server.py）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)

from chanlun_oop.viz.replay import DEFAULTS, FREQS, make_player  # noqa: E402

DEFAULT = DEFAULTS


def build(code=DEFAULTS['code'], freq=DEFAULTS['freq'], start=None, end=None, name=None, source='local', mode='old',
          out=None, full=True, seg_start=None, seg_end=None, piv_freq=DEFAULTS['piv_freq'], piv_start=None,
          piv_end=None, data_from=None, data_to=None, verbose=True, ml_freqs=DEFAULTS['ml_freqs'], ml_start=None,
          ml_end=None, ml_top=None, bt=DEFAULTS['bt']):
    """生成回放页面，返回文件路径。窗口参数的写法见模块说明；data_from / data_to 限定取数的日期范围。"""
    player, info = make_player(code, freq, start, end, name, source, mode, seg_start, seg_end, piv_freq, piv_start,
                               piv_end, data_from, data_to, ml_freqs, ml_start, ml_end, ml_top, bt)
    if out is None:                                       # 文档用的那一份只在全部默认时覆盖
        name_ = '缠论算法回放.html' if info.doc else '缠论算法回放_%s_%s.html' % (info.code.replace('.', ''), freq)
        out = os.path.join(PROJECT, 'docs', 'html', name_)
    path = player.save(out, full=full)
    if verbose:
        print('\n'.join(info.lines))
    return path


def main():
    ap = argparse.ArgumentParser(description='生成缠论算法回放页面（单个 HTML 文件）')
    ap.add_argument('--code', default=DEFAULTS['code'], help='股票代码，例如 600036.SH、000001.SZ、600036')
    ap.add_argument('--freq', default=DEFAULTS['freq'], help='Step 1–4 用的K线周期：' + ' '.join(FREQS))
    ap.add_argument('--name', default=None, help='股票名称（只用于页面标题）')
    ap.add_argument('--source', default='local', choices=['local', 'long', 'tushare'],
                    help='local：clfree/cl_testdata 里的 1 分钟数据合成；long：cl_testdata_long（2019 年起，前复权，'
                         '专题 2）；tushare：用 clfree 的 TSDataSource 现取')
    ap.add_argument('--data-from', default=None, help='取数的起始日期（YYYY-MM-DD），默认取数据源的默认范围')
    ap.add_argument('--data-to', default=None, help='取数的截止日期（YYYY-MM-DD），默认到最新')
    ap.add_argument('--mode', default='old', choices=['old', 'new'], help='旧笔 / 新笔')
    ap.add_argument('--start', default=None, help='Step 1–3 窗口的起点：序号、负数（从最后往前数）或日期')
    ap.add_argument('--end', default=None, help='Step 1–3 窗口的终点（同上）')
    ap.add_argument('--seg-start', default=None, help='Step 4 线段窗口的起点（同上）')
    ap.add_argument('--seg-end', default=None, help='Step 4 线段窗口的终点（同上；不大于起点则不生成）')
    ap.add_argument('--piv-freq', default=DEFAULTS['piv_freq'], help="Step 5、Step 6 和专题用的K线周期（'' 则不生成）")
    ap.add_argument('--piv-start', default=None, help='Step 5 窗口的起点（同上），默认全部数据')
    ap.add_argument('--piv-end', default=None, help='Step 5 窗口的终点（同上）')
    ap.add_argument('--ml-freqs', default=','.join(DEFAULTS['ml_freqs']),
                    help="Step 9：第一个周期是最基本的图（只在它上面画线段，往上递归），逗号分隔（'' 则不生成），"
                         "默认 1min,5min,30min")
    ap.add_argument('--ml-start', default=None, help='Step 9 窗口的起点（最小周期K线；同上），默认全部数据')
    ap.add_argument('--ml-end', default=None, help='Step 9 窗口的终点（同上）')
    ap.add_argument('--ml-top', default=None, help='（不再使用：区间套从有中枢的最高一级开始）')
    ap.add_argument('--bt', default=DEFAULTS['bt'],
                    help="Step 10 重放的程式：入场@级别，例如 B3@5分钟、B3+x@30分钟、NEST@5分钟、SL@5分钟、"
                         "L38@5分钟、L39@5分钟、L25@30分钟（专题 2）（级别是递归出的；写 5min 也认；'' 则不生成）")
    ap.add_argument('--out', default=None, help='输出文件，默认 docs/html/ 下')
    a = ap.parse_args()
    try:
        path = build(a.code, a.freq, a.start, a.end, a.name, a.source, a.mode, a.out, seg_start=a.seg_start,
                     seg_end=a.seg_end, piv_freq=a.piv_freq, piv_start=a.piv_start, piv_end=a.piv_end,
                     data_from=a.data_from, data_to=a.data_to, ml_freqs=a.ml_freqs, ml_start=a.ml_start,
                     ml_end=a.ml_end, ml_top=a.ml_top, bt=a.bt)
    except (ValueError, FileNotFoundError) as e:
        sys.exit('没有生成：%s' % e)
    print('回放页面：', path)


if __name__ == '__main__':
    main()
