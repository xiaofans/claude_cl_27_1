# -*- coding: utf-8 -*-
"""
多级别K线图服务（仿 server4 / ESChartService4，默认端口 5004）：

    python examples/echarts_server.py                                   # 打开 http://127.0.0.1:5004/cl?code=600188.SH&target=30min
    python examples/echarts_server.py --code 000423.SZ --target 5min
    python examples/echarts_server.py --host 0.0.0.0 --no-browser       # 和 server4 一样让局域网也能访问
    python examples/echarts_server.py --echarts D:/js/echarts.min.js    # 没网时用本地的 ECharts

URL 与 server4 相同：/cl?date=20261030&code=600188.SH&freq=1min&target=30min&current=1，另有 src / bars / depth / bi /
seg（线段的划分：std 标准模式（默认）/ std0 / old 旧做法 / v3 chan_v3；见 chanlun_oop/viz/echarts_server.py）。

不起服务、只存一个文件：
    python examples/echarts_server.py --save 600188_多级别.html --code 600188.SH --date 20261030
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from chanlun_oop.viz.echarts_page import save_page  # noqa: E402
from chanlun_oop.viz.echarts_server import DEFAULT_PORT, DEFAULT_TARGET, ChartService, serve  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description='多级别K线图服务（仿 ESChartService4）')
    ap.add_argument('--host', default='127.0.0.1', help='监听地址；0.0.0.0 让别的机器也能访问（同 server4）')
    ap.add_argument('--port', type=int, default=DEFAULT_PORT, help='端口，默认 %d' % DEFAULT_PORT)
    ap.add_argument('--code', default='', help='打开浏览器时显示的股票')
    ap.add_argument('--target', default=DEFAULT_TARGET, help='目标级别：1min / 5min / 30min / D / W')
    ap.add_argument('--echarts', default='', help='本地 echarts.min.js 的路径（默认找 clfree/templates/echarts.min.js，没有就用 CDN）')
    ap.add_argument('--no-browser', dest='browser', action='store_false', help='不自动打开浏览器')
    ap.add_argument('--save', default='', help='不起服务，把这只股票的图存成 HTML 文件')
    ap.add_argument('--date', default='', help='--save 时用：画到哪一天（YYYYMMDD）')
    ap.add_argument('--src', default='auto', help='--save 时用：auto / long / local / tushare')
    ap.add_argument('--bars', default='', help='--save 时用：最多几根K线（默认 192000）')
    ap.add_argument('--seg', default='', help='--save 时用：线段的划分 std（默认，标准模式）/ std0 / old（旧做法）/ v3（chan_v3）')
    a = ap.parse_args()
    service = ChartService(echarts_file=a.echarts or None)
    if a.save:
        q = {'code': a.code, 'date': a.date, 'src': a.src, 'target': a.target}
        if a.bars:
            q['bars'] = a.bars
        if a.seg:
            q['seg'] = a.seg
        text, meta, pp = service.model(q)
        save_page(a.save, json.loads(text), state=pp['view'], params=dict(pp['data'], code=meta['code']), server=False)
        print('已存：%s' % os.path.abspath(a.save))
        return
    serve(a.host, a.port, a.browser, service=service, code=a.code, target=a.target)


if __name__ == '__main__':
    main()
