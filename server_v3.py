# -*- coding: utf-8 -*-
"""
chan_v3 的可视化服务（仿 server4，端口 5003）。

    python server_v3.py
    http://127.0.0.1:5003/cl?date=20261009&code=001317.SZ&freq=1min&target=5min&current=1

参数与 server4 相同：code / date / freq / current / ccount / target。另外：
    bi=new           用 81 课的新笔（默认 old，77 课的老笔）
    src=local        不连 tushare，读 clfree/cl_testdata/<code>.csv.gz（只有 1 分钟数据，其它周期由它合成）
级别按原文：线段构成 freq 本级别的中枢（1 分钟图 → 1min），往上依次 5min、30min、D……
数据不够时 target 自动退到能算出的最高级别，标题里会注明。
环境变量 ECHARTS_HOST：离线时把 echarts.min.js 放进 templates，设 ECHARTS_HOST=/templates/
"""
import os
import platform
import traceback

from flask import Flask, request
from jinja2 import Environment, FileSystemLoader
from pyecharts.globals import CurrentConfig

try:
    from jinja2 import Markup                  # 与 server4 相同（Jinja2 < 3.1）
except ImportError:
    from markupsafe import Markup              # Jinja2 3.1 以后 Markup 在 markupsafe 里

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, 'templates') if platform.system() == 'Windows' else '/root/projects/clfree/templates'
if not os.path.isdir(TEMPLATES):
    TEMPLATES = os.path.join(HERE, 'templates')
CurrentConfig.GLOBAL_ENV = Environment(loader=FileSystemLoader(TEMPLATES))
if os.environ.get('ECHARTS_HOST'):
    CurrentConfig.ONLINE_HOST = os.environ['ECHARTS_HOST']

from ESChartServiceV3 import ESChartServiceV3  # noqa: E402

app = Flask(__name__, static_folder=TEMPLATES, template_folder=TEMPLATES)


@app.route('/', methods=['GET'])
def index():
    return 'CHAN V3：/cl?date=20261009&code=001317.SZ&freq=1min&target=5min&current=1'


@app.route('/cl', methods=['GET'])
def cl():
    a = request.args
    code, date, freq = a.get('code'), a.get('date'), a.get('freq', '1min')
    print('code:', code, 'date:', date, 'freq:', freq, 'target:', a.get('target'))
    try:
        chart = ESChartServiceV3(code=code, date=date, freq=freq, current=a.get('current', '0'),
                                 current_count=a.get('ccount', '-1'), target=a.get('target'),
                                 bi=a.get('bi', 'old'), src=a.get('src', 'ts'))
        return Markup(chart.draw_chart().render_embed())
    except Exception as e:
        traceback.print_exc()
        return '出错：%s' % e, 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003)
