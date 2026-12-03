from db.basic.FilterKindStockModel import get_filter_lind_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
from ts_hx_finder_c4 import buy_sell as w_buy_sell
import time
import datetime
from db.basic.TwoLevelUniverseModel2 import create_stock_universe_item
from db.basic.TwoLevelUniverseModel2 import remove_universe_stock
from db.basic.TwoLevelUniverseModel2 import remove_universe_stock2
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list3
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list2

from db.basic.TwoLevelStockSignalModel import create_stock_universe_item as add_two_level_signal_stock

from multiprocessing import Pool
import random
import numpy as np
from push.push_mail import send_qq_mail
from py_ts_macd_area3 import cal_stock_ld



def filter_sub_pz(date,freq,type,sub_freq1,sub_freq2):
    cl = get_filter_lind_list(date=date,kind='not_grow',freq=freq,type=type)
    total_arr = []
    for c in cl:
        if c.code not in total_arr:
            total_arr.append(c.code)
    for stock in total_arr:
       isBuy1Like =  filter_sub_pz_single(code=stock,date=date,freq1=sub_freq1)
       if isBuy1Like:
           # buy_list = w_cl_zs_fx(code=stock, date=date, freq=sub_freq2)
           # if len(buy_list) >= 0:
           #     print(
           #         '########################################################################################################')
           #     con1 = False
           #     buyType = ''
           #     for bl in buy_list:
           #         buyType = bl['subType']
           #         if buyType == 'seg_buy':
           #             continue
           #         con1 = buyType == 'buy1' or buyType == 'buy2' or buyType == 'buy3'
               # if not con1:
               #     buyType = 'ws'
               #     con1 = True
               if isBuy1Like:
                   print('code:', stock, 'growed new zs!')
                   remove_universe_stock(code=str(stock), date=str(date))
                   create_stock_universe_item(code=str(stock), date=str(date), l1date=str(date), l1freq=str(sub_freq1),newZS=str(''),l2freq=str(sub_freq2),l1type=str(type),lastLine=str(''))


def filter_sub_pz_single(code,date,freq1):
    tsds = TSDataSource()
    new_l2_lines, new_l2_zss,data = cl_zs_fx(code=code,date=date,freq=freq1)
    # 下上下三段式
    isZSGrowing = False
    isPZBC = False
    try:
        new_last_zs = eval(new_l2_zss[-1])
        zs_time_con = new_last_zs['end_time'] == new_l2_lines[-4]['end_time']
        line_down_con = new_l2_lines[-3]['start_price'] > new_l2_lines[-3]['end_price']
        line_up_con = new_l2_lines[-2]['start_price'] < new_l2_lines[-2]['end_price']
        line_down_con2 = new_l2_lines[-1]['start_price'] > new_l2_lines[-1]['end_price']
        isZSGrowing = zs_time_con and line_down_con and line_up_con and line_down_con2
        macd_area, min_diff, max_diff = cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq1,seg=new_l2_lines[-1],data=data)
        macd_area2, min_diff2, max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq1,
                                                     seg=new_l2_lines[-3], data=data)
        if new_l2_lines[-1]['end_price'] < new_l2_lines[-3]['end_price'] and macd_area > macd_area2:
            isPZBC  = True
    except Exception as e:
        print(e)
    return isZSGrowing and isPZBC


def w_cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    buy_list = w_buy_sell(code, date, df, freq)
    return buy_list

def cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    return lines_arr, pro_a_arr,df


if __name__ == "__main__":
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20230701','20230731')
    # dateArr = ['20230705']
    for date in dateArr:
        send_qq_mail('Filter new zs','date:'+date+'start')
        pre_trade_date = tsds.formatDateDB(tsds.getPreTradeDate(date))
        filter_sub_pz(date=tsds.formatDateDB(date),freq='60min',type='buy3',sub_freq1='15min',sub_freq2='1min')
        send_qq_mail('Filter new zs', 'date:' + date + 'end')
        # filter_stocks_multiprocess(tsds.formatDateDB(date),freq_l1='60min',freq_l2='30min',type_l1='buy3',pre_trade_date=pre_trade_date)