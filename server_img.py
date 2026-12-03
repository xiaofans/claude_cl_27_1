from jinja2 import Markup, Environment, FileSystemLoader
from pyecharts.globals import CurrentConfig
from snapshot_selenium import snapshot as driver
from pyecharts.render import make_snapshot
from ts_data_source import TSDataSource

import os
import sys,platform
print(platform.system())

# 关于 CurrentConfig，可参考 [基本使用-全局变量]
if platform.system() == 'Windows':
    CurrentConfig.GLOBAL_ENV = Environment(loader=FileSystemLoader("templates"))
else:
    CurrentConfig.GLOBAL_ENV = Environment(loader=FileSystemLoader("/root/projects/clfree/templates"))

from pyecharts import options as opts
from pyecharts.charts import Bar
from ESChartService2 import ESChartService2

from k_chart import draw_chart
from apscheduler.schedulers.blocking import BlockingScheduler

watch_stock_dict = {}
watch_stock_dict['code'] = '603721.SH'
watch_stock_dict['date']='20221128'
watch_stock_dict['freq']='5min'
def cl2():
    tsds = TSDataSource()
    chart2= ESChartService2(code=watch_stock_dict['code'],date=watch_stock_dict['date'],freq=watch_stock_dict['freq'],current='1',current_count='-1')
    c = chart2.draw_chart(chart2.data)
    #c = draw_chart()
    datet = tsds.getCurrentDate3()
    path = 'D:\growing_stocks\\'+watch_stock_dict['code']+'_'+datet+'.png'
    make_snapshot(driver,c.render(),path)

#http://127.0.0.1:5000/cl?date=20220624&code=002998.SZ&freq=15min
if __name__ == "__main__":
    scheduler = BlockingScheduler()
    scheduler.add_job(cl2,trigger='interval',minutes=5)
    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
