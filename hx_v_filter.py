from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
import random
from multiprocessing import Pool
import numpy as np
import pandas as pd
from db.basic.VDaysStockUniverseModel import create_stock_universe_item
from db.basic.VDaysStockUniverseModel import get_universe_day_stock_list2

from push.push_mail import send_qq_mail
#1,5,30
tsds = TSDataSource()

def filter_v_filter(date):
    cur_date_ts = tsds.formatDateTS(date)
    pre_date_ts = tsds.getPreTradeDate(cur_date_ts)
    print('cur_date_ts:', cur_date_ts, 'pre_date_ts:', pre_date_ts)
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    t_count = 30
    split_list = np.array_split(stocks, t_count)
    print('split_list:', split_list)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(filter_v_stock, args=(s,cur_date_ts,pre_date_ts,))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    push_mail_v_stocks(date)


def cal_last_line_der(code,date,freq):
    date_for_db = tsds.formatDateDB(date)
    print('processing:', code, 'freq:', '******************************************************************'+freq)

    df = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 250*2*2*2), date,
                                        freq)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date_for_db, df, freq)
    last_line = lines_arr[-1]
    if last_line['start_price'] > last_line['end_price']:
        return -1
    else:
        return 1

def filter_v_stock(x,cur_date_ts,pre_date_ts):
    date_for_db = tsds.formatDateDB(cur_date_ts)
    for i in x:
        try:
            if str(i).startswith('300') or str(i).startswith('301'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688') or str(i).startswith('689'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue

            line_der = cal_last_line_der(code=i,date=pre_date_ts,freq='30min')
            if line_der == -1:
                line_der = cal_last_line_der(code=i,date=cur_date_ts,freq='30min')
                if line_der == 1:
                    line_der = cal_last_line_der(code=i, date=pre_date_ts, freq='5min')
                    if line_der == -1:
                        line_der = cal_last_line_der(code=i, date=cur_date_ts, freq='5min')
                        if line_der == 1:
                            line_der = cal_last_line_der(code=i, date=pre_date_ts, freq='1min')
                            if line_der == -1:
                                line_der = cal_last_line_der(code=i, date=cur_date_ts, freq='1min')
                                if line_der == 1:
                                    create_stock_universe_item(code=str(i),name='',date=str(date_for_db))
            else:
                continue


        except Exception as e:
            print('error:',e)


def push_mail_v_stocks(date):
    cursor = get_universe_day_stock_list2(date=date)
    stock_arr = []
    for c in cursor:
        if c.code not in stock_arr:
            stock_arr.append(c.code)
    send_qq_mail('V STOCK date:'+date,str(stock_arr))


if __name__ == '__main__':
    date = '2023-07-14'
    filter_v_filter(date)
    # filter_v_stock(['603811.SH'],'20230522','20230519')
    # date = '2023-07-06'
    # filter_v_filter(date)
