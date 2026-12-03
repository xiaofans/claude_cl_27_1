import time

from jinja2 import Markup, Environment, FileSystemLoader
from pyecharts.globals import CurrentConfig
from snapshot_selenium import snapshot as driver
from pyecharts.render import make_snapshot
from ts_data_source import TSDataSource

import os
import sys,platform
print(platform.system())
import numpy as np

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


from ts_data_source import TSDataSource
from db.basic.JQDayRecordModel import get_day_record

tsds = TSDataSource()
dateArr = tsds.getTradeDate('20221001','20221231')
buy_dict = {}
sell_dict = {}
total_arr = []
for date in dateArr:
    date_db = tsds.formatDateDB(date)
    stock_arr = get_day_record(date_db)
    for s in stock_arr:
        jq_code = s.code
        c1 = jq_code.split('.')[0]
        c2 = jq_code.split('.')[1]
        recode = c1
        if c2 == 'XSHE':
            recode += '.SZ'
        elif c2 == 'XSHG':
            recode += '.SH'
        else:
            recode+= '.BJ'
        if s.type == 'buy':
            buy_dict[recode] = date
        else:
            sell_dict[recode] = date
for key in buy_dict.keys():
    m_dict = {}
    m_dict['code'] = key
    m_dict['buy_date'] = buy_dict[key]
    if key in sell_dict.keys():
        m_dict['sell_date'] = sell_dict[key]
    else:
        m_dict['sell_date'] = '-'
    total_arr.append(m_dict)
print(total_arr)
date_list = dateArr.tolist()
date_list.reverse()
save_path = 'D:\jq_stocks\\'
for stock in total_arr:
    code = stock['code']
    buy_date = stock['buy_date']
    sell_date = stock['sell_date']
    if sell_date == '-':
        continue
    buy_index = date_list.index(buy_date)
    sell_index = date_list.index(sell_date)
    print('buy_index:',buy_index,'sell_index:',sell_index)
    for i in range(buy_index,sell_index+1):
        if i >= len(date_list):
            continue
        # date = tsds.formatDateDB(dateArr[i])
        chart2 = ESChartService2(code=code, date=date_list[i],
                                 freq='D', current='0', current_count='0')
        c = chart2.draw_chart(chart2.data)
        # c = draw_chart()
        path_dir = save_path+code#+'\\'
        # if not os.path.exists(path_dir):
        #     os.mkdir(path_dir)
        path = path_dir+date_list[i] + '.png'
        make_snapshot(driver, c.render(), path)
        time.sleep(10)
        break
