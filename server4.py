from flask import Flask,request
from jinja2 import Markup, Environment, FileSystemLoader
from pyecharts.globals import CurrentConfig

import sys,platform
print(platform.system())

# 关于 CurrentConfig，可参考 [基本使用-全局变量]
if platform.system() == 'Windows':
    CurrentConfig.GLOBAL_ENV = Environment(loader=FileSystemLoader("templates"))
else:
    CurrentConfig.GLOBAL_ENV = Environment(loader=FileSystemLoader("/root/projects/clfree/templates"))

from pyecharts import options as opts
from pyecharts.charts import Bar
from ESChartService4 import ESChartService4

from k_chart import draw_chart

if platform.system() == 'Windows':
    app = Flask(__name__, static_folder="templates",
                template_folder='templates')
else:
    app = Flask(__name__, static_folder="/root/projects/clfree/templates",
                template_folder='/root/projects/clfree/templates')


def bar_base() -> Bar:
    c = (
        Bar()
        .add_xaxis(["衬衫", "羊毛衫", "雪纺衫", "裤子", "高跟鞋", "袜子"])
        .add_yaxis("商家A", [5, 20, 36, 10, 75, 90])
        .add_yaxis("商家B", [15, 25, 16, 55, 48, 8])
        .set_global_opts(title_opts=opts.TitleOpts(title="Bar-基本示例", subtitle="我是副标题"))
    )
    return c


@app.route("/",methods=['GET'])
def index():
   return 'HELL CL,BY ZHUANXI'

@app.route("/cl",methods=['GET'])
def cl():
    code = request.args.get('code')
    date=request.args.get('date')
    freq=request.args.get('freq')
    current = request.args.get('current')
    current_count = request.args.get('ccount')
    target = request.args.get('target')
    if current is None:
        current = '0'
    if current_count is None:
        current_count='-1'
    print('code:',code,'date:',date,'freq:',freq,'current:',current)
    chart2= ESChartService4(code=code,date=date,freq=freq,current=current,current_count=current_count,target=target)
    c = chart2.draw_chart(chart2.data)
    #c = draw_chart()
    return Markup(c.render_embed())

#http://127.0.0.1:5000/cl?date=20220624&code=002998.SZ&freq=15min
if __name__ == "__main__":
    #app.run()
    app.run(host='0.0.0.0', port=5002)