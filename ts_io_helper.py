
import pandas as pd

from db.basic.CLDayStockInfoModel import get_cl_day_stock_list
from db.basic.CLDayStockInfoModel import get_cl_day_stock_info
from ts_data_source import TSDataSource
import random

from ESHangYe import ESHangYe
from db.basic.SignalDayStockInfoModel import *
from db.basic.FilterKindStockModel import get_filter_lind_list


from sqlalchemy import create_engine
from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list
from db.basic.StrengthDayStockInfoModel import *

from db.basic.TradingS_Constant import CURRENT_SQL_SERVER

def io_macd_golden(date,freq,type):
    esh = ESHangYe()
    total_list = esh.get_stock_macd_gloden()
    print('total:',total_list)
    total_arr = []
    stock_arr = get_signal_day_stock_list(date=date, freq=freq, type=type)
    for s in stock_arr:
        if s.code in total_list:
            print(s.code)

def io_to_txt2(date,freq,type):
    total_arr = []
    stock_arr  = get_filter_lind_list(date=date, freq=freq,type=type,kind='not_grow')
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    file_path = 'D:\selected_stocks\\' + date +'_'+freq+'_'+type+ '.txt'
    f = open(file_path, 'w')
    for r in total_arr:
        f.write(r)
        f.write('\n')
    f.close()

def io_to_txt(date,freq,type):
    total_arr = []
    stock_arr  = get_signal_day_stock_list(date=date, freq=freq,type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    file_path = 'D:\selected_stocks\\' + date +'_'+freq+'_'+type+ '.txt'
    f = open(file_path, 'w')
    for r in total_arr:
        f.write(r)
        f.write('\n')
    f.close()


def io_to_diff_txt(pre_date,date,freq,type):
    total_arr = []
    pre_total_arr=[]
    stock_pre_arr = get_signal_day_stock_list(date=pre_date, freq=freq, type=type)
    for s in stock_pre_arr:
        if s.code not in pre_total_arr:
            pre_total_arr.append(s.code)

    stock_arr  = get_signal_day_stock_list(date=date, freq=freq,type=type)
    for s in stock_arr:
        if s.code not in total_arr and s.code not in pre_total_arr:
            total_arr.append(s.code)
    file_path = 'D:\selected_stocks\\' + date +'_'+freq+'_'+type+ '_new_born.txt'
    f = open(file_path, 'w')
    for r in total_arr:
        f.write(r)
        f.write('\n')
    f.close()

# io_to_txt('2022-11-10','5min','s9')
# io_to_diff_txt('2022-11-09','2022-11-10','5min','s9')
# io_macd_golden('2022-11-18','5min','s40')
io_to_txt2('2023-06-26','30min','buy3')