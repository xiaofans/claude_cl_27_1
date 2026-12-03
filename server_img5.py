from db.basic.JQDayRecordModel import get_day_record
from ts_data_source import TSDataSource
import os
from ESChartService2 import ESChartService2
from pyecharts.render import make_snapshot
import time
from snapshot_selenium import snapshot as driver


def generate_img(date):
    save_path = 'D:\\dbuy\\'
    tsds = TSDataSource()
    date_db = tsds.formatDateDB(date)
    next_date = tsds.getNextTradeDate(date)
    next_date_db = tsds.formatDateDB(next_date)
    date_stock_list = get_day_record(date=date_db)
    c_path = save_path
    for s in date_stock_list:
        if s.type == 'sell':
            continue
        code1 = s.code.split('.')[0]
        code2 = s.code.split('.')[1]
        code = code1
        if code2 == 'XSHE':
            code = code + '.SZ'
        else:
            code = code + '.SH'
        try:
            chart2 = ESChartService2(code=code, date=next_date,
                                 freq='D', current='0', current_count='0')
            c = chart2.draw_chart(chart2.data)
            path = c_path + s.code + '.png'
            make_snapshot(driver, c.render(), path)
            time.sleep(5)
        except Exception as e:
            print(e)

def g_i():
    tsds = TSDataSource()
    da = tsds.getTradeDate('20230101','20230930')
    for d in da:
        print('processing:',d)
        generate_img(d)
if __name__ == "__main__":
    g_i()
