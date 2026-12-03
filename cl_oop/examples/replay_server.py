# -*- coding: utf-8 -*-
"""
本地回放服务：在浏览器里输入股票代码，现取数据、现算，看这只股票的算法回放（包含处理、分型、笔、线段、中枢）。

    python examples/replay_server.py                         # 打开 http://127.0.0.1:8765/
    python examples/replay_server.py --code 600036.SH        # 打开时直接显示这只股票
    python examples/replay_server.py --port 9000 --no-browser

数据源：本地数据（clfree/cl_testdata 里的 1 分钟线合成各周期），或 tushare 现取（clfree/ts_data_source.py）。
只监听本机，按 Ctrl+C 退出。说明见 chanlun_oop/viz/server.py。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from chanlun_oop.viz.server import serve  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description='缠论算法回放的本地服务：在页面里输入股票代码看回放')
    ap.add_argument('--host', default='127.0.0.1', help='监听地址，默认只监听本机')
    ap.add_argument('--port', type=int, default=8765, help='端口，默认 8765')
    ap.add_argument('--code', default='', help='打开浏览器时直接显示的股票')
    ap.add_argument('--no-browser', dest='browser', action='store_false', help='不自动打开浏览器')
    a = ap.parse_args()
    serve(a.host, a.port, a.browser, code=a.code)


if __name__ == '__main__':
    main()
