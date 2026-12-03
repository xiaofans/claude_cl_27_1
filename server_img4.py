from db.basic.ZBSPointL2DayRecordModel import get_stock_zbs_point_l2_day_list
from ts_data_source import TSDataSource
import os
from ESChartService2 import ESChartService2
from pyecharts.render import make_snapshot
import time
from snapshot_selenium import snapshot as driver


def generate_img(date):
    save_path = 'D:\\rs1\\'
    b_dir_1 =  save_path + 'buy1\\'
    b_dir_2 = save_path + 'buy2\\'
    b_dir_3 = save_path + 'buy3\\'
    s_dir_1 = save_path + 'sell1\\'
    s_dir_2 = save_path + 'sell2\\'
    s_dir_3 = save_path + 'sell3\\'
    if not os.path.exists(b_dir_1):
        os.mkdir(b_dir_1)
    if not os.path.exists(b_dir_2):
        os.mkdir(b_dir_2)
    if not os.path.exists(b_dir_3):
        os.mkdir(b_dir_3)
    if not os.path.exists(s_dir_1):
        os.mkdir(s_dir_1)
    if not os.path.exists(s_dir_2):
        os.mkdir(s_dir_2)
    if not os.path.exists(s_dir_3):
        os.mkdir(s_dir_3)
    tsds = TSDataSource()
    date_db = tsds.formatDateDB(date)
    next_date = tsds.getNextTradeDate(date)
    next_date_db = tsds.formatDateDB(next_date)
    date_stock_list = get_stock_zbs_point_l2_day_list(date=date_db)
    c_path = ''
    for s in date_stock_list:
        if s.buy_type == 'buy1':
            c_path = b_dir_1
        elif s.buy_type == 'buy2':
            c_path = b_dir_2
        elif s.buy_type == 'buy3':
            c_path = b_dir_3
        elif s.buy_type == 'sell1':
            c_path = s_dir_1
        elif s.buy_type == 'sell2':
            c_path = s_dir_2
        elif s.buy_type == 'sell3':
            c_path = s_dir_3
        try:
            chart2 = ESChartService2(code=s.code, date=next_date,
                                 freq='1min', current='0', current_count='2')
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
