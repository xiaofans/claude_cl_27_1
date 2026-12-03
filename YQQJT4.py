from db.basic.TransferUniverseModel import get_filter_lind_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
import time
import datetime
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list2
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list3
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list33
from db.basic.TwoLevelUniverseyqModel import get_universe_day_stock_list

from db.basic.TwoLevelStockSignalModel import create_stock_universe_item as add_two_level_signal_stock

from multiprocessing import Pool
import random
import numpy as np
from push.push_mail import send_qq_mail
from ts_hx_finder_c5 import buy_sell as w_buy_sell
from ts_hx_finder_c5 import seg_force
from py_ts6 import calculate_macd_near_zero_with_dates
from py_ts6 import calculate_dif_dea_near_zero_with_dates

from ESHangYe import ESHangYe
import traceback

from db.basic.SignalStockUniverseModel2 import create_stock_universe_item as add_signal_stock
from db.basic.SignalStockUniverseModel2 import remove_universe_stock2 as remove_signal_stock

from db.basic.TwoLevelUniverseModel2 import get_day_grow_line_list
from db.basic.TwoLevelUniverseModel2 import get_day_grow_zs_list
from db.basic.TwoLevelUniverseModel2 import get_day_grow_zs_line_list

from db.basic.TwoLevelUniverseModel2 import get_day_all_hx_list

from py_ts6 import calculate_macd_near_zero_with_dates2

from ESHangYe import ESHangYe

import pandas as pd

from db.basic.TwoLevelUniverseyqModel import create_stock_universe_item
from py_ts5 import cal_stock_pz_bc_leave_zs_2
from py_ts5 import cal_stock_trend_bc2

from db.basic.YQQJTCheckRecordModel import add_qjt_check_record
from db.basic.YQQJTCheckRecordModel import get_qjt_check_record_list
from db.basic.YQQJTCheckRecordModel import clean_qjt_check_record
from py_ts6 import calculate_is_near_first_macd_up_cycle
import datetime

import os

from db.basic.DayRecordModel import get_day_record_freq_subtype
from macd_helper import cal_macd_z_num
from py_ts6 import calculate_is_macd_near_zero

def is_line_equals(line1, line2):
    if line1['start_price'] == line2['start_price'] and \
            line1['end_price'] == line2['end_price'] and \
            line1['start_time'] == line2['start_time'] and \
            line1['end_time'] == line2['end_time']:
        return True
    else:
        return False


def is_zs_not_equals(zs1, zs2):
    if zs1['zg'] != zs2['zg'] and \
            zs1['gg'] != zs2['gg'] and \
            zs1['dd'] != zs2['dd'] and \
            zs1['zd'] != zs2['zd'] and \
            zs1['start_time'] != zs2['start_time'] and \
            zs1['end_time'] != zs2['end_time']:
        return True
    else:
        return False


def is_zs_equals(zs1, zs2):
    if zs1['zg'] == zs2['zg'] and \
            zs1['gg'] == zs2['gg'] and \
            zs1['dd'] == zs2['dd'] and \
            zs1['zd'] == zs2['zd'] and \
            zs1['start_time'] == zs2['start_time'] and \
            zs1['end_time'] == zs2['end_time']:
        return True
    else:
        return False


def cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    return lines_arr, pro_a_arr


def w_cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    buy_list = w_buy_sell(code, date, df, freq)
    return buy_list

def w_cl_zs_fx2(code, date, freq,df):
    buy_list = w_buy_sell(code, date, df, freq)
    return buy_list

def cook_cursor(cursor):
    code_arr = []
    dict_arr = []
    for c in cursor:
        if c.code not in code_arr:
            code_arr.append(c.code)
            dict = {}
            dict['code'] = c.code
            dict['date'] = c.date
            dict['filter_kind_date'] = c.filter_kind_date
            dict['kind'] = c.kind
            dict['freq'] = c.freq
            dict['type'] = c.type
            # dict['subType'] = c.subType
            dict_arr.append(dict)
    return dict_arr


def str_to_date5(date_str):
    """
    将 "%Y-%m-%d %H:%M:%S" 字符串类型转换为 "%Y%m%d" 类型的函数

    Args:
        date_str: "%Y-%m-%d %H:%M:%S" 格式的字符串

    Returns:
        "%Y%m%d" 格式的字符串
    """
    # 将字符串转换为 datetime 对象
    dt = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    # 格式化 datetime 对象为 "%Y%m%d" 字符串
    new_date_str = dt.strftime("%Y%m%d")
    return new_date_str

# def str_to_date(date_str):
#     date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").timetuple())
#     return date_ts

def str_to_date(date_str):
    """
    将字符串转换为日期时间戳

    Args:
        date_str (str): 日期字符串，支持两种格式：%Y-%m-%d %H:%M:%S 和 %Y-%m-%d %H:%M

    Returns:
        int: 日期时间戳
    """
    date_str = str(date_str)
    try:
        # 尝试使用第一种格式解析日期字符串
        date_time = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        # 如果第一种格式解析失败，则尝试使用第二种格式
        try:
            date_time = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M")
        except ValueError:
            try:
                date_time = datetime.datetime.strptime(date_str, "%Y%m%d")
            except ValueError:
                # 如果两种格式都解析失败，则抛出异常
                raise ValueError(f"无法解析日期字符串：{date_str}")

    # 将日期时间转换为时间戳
    date_ts = time.mktime(date_time.timetuple())
    return date_ts

def str_to_date4(date_str):
    date_str = str(date_str)
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M").timetuple())
    return date_ts

def str_to_date3(date_str):
    date_str = str(date_str)
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y%m%d").timetuple())
    return date_ts


def str_to_date2(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d").timetuple())
    return date_ts


def filter_stocks_multiprocess(date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date,next_trade_date,filter_mode):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()

    # l1 not grow
    stock_l1_cursor = get_filter_lind_list(date=date, kind='not_grow', freq=freq_l1, type=type_l1)
    # stock_l1_cursor = get_day_record_freq_subtype(date=date, type='buy',subType=type_l1,freq=freq_l1)
    stock_l1_dict = cook_cursor(stock_l1_cursor)
    random.shuffle(stock_l1_dict)
    t_count = 15
    filterRangeCount = len(stock_l1_dict)
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    if t_count == 0:
        t_count = 1
    split_list = np.array_split(stock_l1_dict, t_count)
    p = Pool(t_count)
    print('split_list:', split_list)
    process_list = []
    for s in split_list:
        p.apply_async(filter_stocks, args=(s, date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date,next_trade_date,filter_mode))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def check_filter_stocks_multi_process(date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date,next_trade_date,filter_mode):
    tsds = TSDataSource()
    dateArr = [date]
    all_stocks_list = []
    un_filter_stock_list = []
    filter_stock_list = []
    print('date:', date)
    dateDB = date
    stock_list = get_filter_lind_list(date=dateDB, kind='not_grow', freq=freq_l1, type=type_l1)
    # stock_list = get_day_record_freq_subtype(date=date, type='buy',subType=type_l1,freq=freq_l1)
    stock_code_list = []
    for sl in stock_list:
        if sl.code not in stock_code_list:
            stock_code_list.append(sl.code)
            stock_info_dict = {}
            stock_info_dict['code'] = sl.code
            stock_info_dict['date'] = dateDB
            stock_info_dict['freq'] = freq_l1
            stock_info_dict['type'] = type_l1
            if not is_dict_in_list(stock_info_dict, all_stocks_list):
                all_stocks_list.append(stock_info_dict)
    print('date:', date, 'stocks:', stock_code_list)
    print(all_stocks_list)
    filtered_c_list = get_qjt_check_record_list(date=dateDB,filterMode=filter_mode)
    for cl in filtered_c_list:
        stock_info_dict = {}
        stock_info_dict['code'] = cl.code
        stock_info_dict['date'] = cl.date
        stock_info_dict['freq'] = freq_l1
        stock_info_dict['type'] = type_l1
        if not is_dict_in_list(stock_info_dict, filter_stock_list):
            filter_stock_list.append(stock_info_dict)
    ## 开始检查未过滤的股票
    for sd in all_stocks_list:
        if not is_dict_in_list(sd, filter_stock_list):
            un_filter_stock_list.append(sd)
    push_process_mes('MISSED STOCKS SIZE:::', 'total:' + str(len(un_filter_stock_list)))
    if len(un_filter_stock_list) == 0:
        return len(un_filter_stock_list)
    random.shuffle(un_filter_stock_list)
    t_count = 15
    if len(un_filter_stock_list) < t_count:
        t_count = len(un_filter_stock_list)
    # all_stocks_list = all_stocks_list[0:29]
    split_list = np.array_split(un_filter_stock_list, t_count)
    print('split_list:', split_list)
    push_process_mes('START UN_FILTER PROCESSING:::', date + '-' + freq_l1 + '-' + type_l1)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(filter_stocks, args=(s, date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date,next_trade_date,filter_mode))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    push_process_mes('END UN_FILTER PROCESSING:::', date + '-' + freq_l1 + '-' + type_l1)
    return len(un_filter_stock_list)


def is_dict_in_list(new_dict, dict_list):
    """
    检查新字典是否已经存在于字典列表中
    """
    isExist = False
    for existing_dict in dict_list:
        if existing_dict['code'] == new_dict['code'] and \
                existing_dict['type'] == new_dict['type'] and \
                existing_dict['freq'] == new_dict['freq']:
            isExist = True
            break
    return isExist


def push_process_mes(title, message):
    send_qq_mail(title, message)


def cook_day_data(dfl2,date):
    trade_time_data = []
    trade_date_data = []
    open_data = []
    close_data = []
    high_data = []
    low_data = []
    vol_data = []
    tor_data = []
    amount_data = []
    if len(dfl2) > 0:
        trade_time_data.append(dfl2['trade_time'].values[-1])
        trade_date_data.append(date)
        open_data.append(dfl2['open'].values[-1])
        high_data.append(dfl2['high'].values[-1])
        close_data.append(dfl2['close'].values[-1])
        low_data.append(dfl2['low'].values[-1])


    d = { 'open': open_data, 'close': close_data, 'high': high_data, 'low': low_data,'trade_date':trade_date_data}
    df_today = pd.DataFrame(data=d)
    df_today_copy = df_today.copy()
    df_today['datetime'] = df_today_copy.index
    return df_today

def filter_stocks(s, date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date,next_trade_date,filter_mode):
    savedPath = 'E:\\yq_sd_mock\\'
    if filter_mode == 'mock':
        savedPath = 'E:\\yq_sd_mock\\'
    elif filter_mode == 'daily':
        savedPath = 'E:\\yq_sd_daily\\'
    elif filter_mode == 'real':
        savedPath = 'E:\\yq_sd_real\\'
    print('TwoLevelFilterStock')
    tsds = TSDataSource()
    eshy = ESHangYe()
    # l1 not grow
    for dict in s:
        print('l1_info:', dict)
        code = dict['code']
        # if code != '601318.SH':
        #     continue
        try:

            # 日线向上 60分钟3买
            freq_l0 = 'D'
            if freq_l1 == 'D':
                freq_l0 = 'W'

            l0_buy_list, l0_zss, l0_lines = w_cl_zs_fx(code=code, date=date, freq=freq_l0)
            if len(l0_lines) == 0 or l0_lines[-1]['start_price'] > l0_lines[-1]['end_price']:
                add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
                                     filterMode=filter_mode)
                continue
            if len(l0_zss) == 0:
                add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
                                     filterMode=filter_mode)
                continue
            l0_zs_1 = eval(l0_zss[-1])
            if str_to_date_time(l0_lines[-1]['start_time']) != str_to_date_time(eval(l0_zs_1['end_time'])):
                add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
                                     filterMode=filter_mode)
                continue

            l1_buy_list, l1_zss, l1_lines = w_cl_zs_fx(code=code, date=date, freq=freq_l1)
            if len(l1_zss) < 2 or len(l1_lines) == 0:
                add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
                                     filterMode=filter_mode)
                continue
            # l1_zs_1 = eval(l1_zss[-1])
            # l1_zs_2 = eval(l1_zss[-2])
            # # 二中枢下降 3买
            # if float(l1_zs_1['zg']) > float(l1_zs_2['zg']) or float(l1_zs_1['zd']) > float(l1_zs_2['zd']):
            #     add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
            #                          filterMode=filter_mode)
            #     continue
            down_date = int((l1_lines[-1]['start_price'] / l1_lines[-1]['end_price'] - 1) * 100)

            # 强势3买
            l1_zss = eval(l1_zss[-1])
            l1_line = l1_lines[-1]
            if l1_lines[-2]['end_price'] < float(l1_zss['gg']):
                add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
                                     filterMode=filter_mode)
                continue
            # 3买且未跌破中枢
            # l1_buy3 = cook_buy_list(l1_buy_list)
            # downRate = (l1_lines[-1]['start_price'] / l1_lines[-1]['end_price'] - 1) * 100
            # if l1_buy3 != 'buy3' and downRate < 50:
            #     add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
            #                          filterMode=filter_mode)
            #     continue

            # dfl0 = tsds.getStockInfoFreqCacheWrapper(code=code,
            #                                          startDate=tsds.getStartByEdate2(
            #                                              tsds.formatDateTS(next_trade_date)),
            #                                          endDate=tsds.formatDateTS(next_trade_date), freq=freq_l0,
            #                                          savedPath=savedPath)
            # dfl1 = tsds.getStockInfoFreqCacheWrapper(code=code,
            #                                          startDate=tsds.getStartByEdate2(
            #                                              tsds.formatDateTS(next_trade_date)),
            #                                          endDate=tsds.formatDateTS(next_trade_date), freq=freq_l1,
            #                                          savedPath=savedPath)
            #
            # l1_new_line_list, l1_new_zs_list, l1_signal, l1_same_trend, l1_support_price, l1_area_signal, l1_break_lines, l1_grow_lines, l1_pre_up_grow_lines = analysis_zss_lines(
            #     code=code, date=date, freq_l1=freq_l0, freq_l2=freq_l1, dfl1=dfl0, dfl2=dfl1, filter_mode=filter_mode,
            #     pre_trade_date=pre_trade_date)
            # if len(l1_new_line_list) != 2:
            #     print('NOT IN CURRENT LEVEL...........................................................................',
            #           code, freq_l1, freq_l2)
            #     add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
            #                          filterMode=filter_mode)
            #     continue

            if filter_mode == 'mock':
                print('mock start::')
                macd_freq = 'D'
                if freq_l1 == '15min':
                    macd_freq = '60min'
                is_macd_near_zero_day = calculate_is_macd_near_zero(stock_code=code, date=date, freq=macd_freq)
                if is_macd_near_zero_day:
                    # dfl0 = tsds.getStockInfoFreqCacheWrapper(code=code,startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),endDate=tsds.formatDateTS(date),freq=freq_l0,savedPath=savedPath)
                    #计算l2 macd
                    dfl1 = tsds.getStockInfoFreqCacheWrapper(code=code,startDate=tsds.getStartByEdate2(tsds.formatDateTS(next_trade_date)),endDate=tsds.formatDateTS(next_trade_date),freq=freq_l1,savedPath=savedPath)
                    range_count =18
                    for i in range(2,range_count):
                        dfl2 = tsds.getStockInfoFreqLastHeadCountCacheWrapper(code=code,startDate=tsds.getStartByEdate2(tsds.formatDateTS(next_trade_date)),endDate=tsds.formatDateTS(next_trade_date),freq=freq_l2,headCount=i,savedPath=savedPath)
                        df_day_l0_current = cook_day_data(dfl2=dfl2,date=tsds.formatDateTS(date))
                        # dfl0_concat = pd.concat([dfl0, df_day_l0_current], ignore_index=True)
                        # print(dfl0_concat['close'])
                        is_macd_near_zero = calculate_macd_near_zero_with_dates2(stock_code=code, date=date, freq='D',df_temp=df_day_l0_current)
                        print('TICK TIME:',dfl2['trade_time'].values[-1],'is_macd_near_zero:',is_macd_near_zero)
                        if is_macd_near_zero:
                            new_line_list, new_zs_list, l2_signal, l2_same_trend, l2_support_price,l2_area_signal,break_lines,grow_lines,pre_up_grow_lines = analysis_zss_lines(code=code, date=date, freq_l1=freq_l1, freq_l2=freq_l2,dfl1=dfl1,dfl2=dfl2,filter_mode=filter_mode,pre_trade_date=pre_trade_date)
                            print('l2_new_line_list:',len(new_line_list),'l2_new_zs_list:',len(new_zs_list),'l2_same_trend:',l2_same_trend)
                            con1 = len(new_line_list) >= 3
                            con2 = l2_signal in (
                            'seg_buy', 'buy1', 'buy2', 'l2_new_up_buy', 'l2_up_growing_buy') or l2_area_signal in (
                                   'pz_down_bc', 'trend_down_bc')
                            if con1 and con2:
                                filter_l3_signal = ''
                                filter_l4_signal = ''
                                if freq_l3 != '':
                                    dfl3 = tsds.getStockInfoFreqLastHeadCountCacheWrapper(code=code,
                                                                                          startDate=tsds.getStartByEdate2(
                                                                                              tsds.formatDateTS(
                                                                                                  next_trade_date)),
                                                                                          endDate=tsds.formatDateTS(
                                                                                              next_trade_date),
                                                                                          freq=freq_l3,
                                                                                          headCount=i * 3 - 2,
                                                                                          savedPath=savedPath)
                                    l3_new_line_list, l3_new_zs_list, l3_signal, l3_same_trend, l3_support_price, l3_area_signal, l3_break_lines,l3_grow_lines,pre_up_grow_lines = analysis_zss_lines(
                                        code=code, date=date, freq_l1=freq_l2, freq_l2=freq_l3, dfl1=dfl2, dfl2=dfl3,
                                        filter_mode=filter_mode, pre_trade_date=pre_trade_date)
                                    con1 = l3_signal in ('seg_buy', 'buy2', 'buy3')
                                    con2_1 = False
                                    con2_2 = False
                                    if len(new_line_list) > 0:
                                        if new_line_list[0]['start_price'] > new_line_list[0]['end_price']:
                                            con2_1 = len(l3_break_lines) == 2
                                            con2_2 = l3_break_lines[0]['start_price'] > l3_break_lines[0]['end_price']
                                        else:
                                            con2_1 = len(l3_new_line_list) == 2
                                            if len(l3_new_line_list) > 0:
                                                con2_2 = l3_new_line_list[0]['start_price'] > l3_new_line_list[0][
                                                    'end_price']
                                    con2 = con2_1 and con2_2
                                    print('filter_l3 con1:', con1, 'con2_1:', con2_1, 'con2_2:', con2_2)
                                    if con1 and con2:
                                        filter_l3_signal = l3_signal
                                if freq_l4 != '':
                                    dfl4 = tsds.getStockInfoFreqLastHeadCountCacheWrapper(code=code,
                                                                                          startDate=tsds.getStartByEdate2(
                                                                                              tsds.formatDateTS(
                                                                                                  next_trade_date)),
                                                                                          endDate=tsds.formatDateTS(
                                                                                              next_trade_date),
                                                                                          freq=freq_l4,
                                                                                          headCount=i * 3 * 5 - 14,
                                                                                          savedPath=savedPath)
                                    l4_new_line_list, l4_new_zs_list, l4_signal, l4_same_trend, l4_support_price, l4_area_signal, l4_break_lines,l4_grow_lines,pre_up_grow_lines = analysis_zss_lines(
                                        code=code, date=date, freq_l1=freq_l2, freq_l2=freq_l3, dfl1=dfl2, dfl2=dfl4,
                                        filter_mode=filter_mode, pre_trade_date=pre_trade_date)
                                    con1 = l4_signal in ('seg_buy', 'buy2', 'buy3')
                                    con2_1 = False
                                    con2_2 = False
                                    con3 = False
                                    if len(new_line_list) > 0 and len(l4_break_lines) > 0:
                                        if new_line_list[0]['start_price'] > new_line_list[0]['end_price']:
                                            con2_1 = len(l4_break_lines) >= 2
                                            con2_2 = l4_break_lines[0]['start_price'] > l4_break_lines[0]['end_price']
                                        else:
                                            con2_1 = len(l4_new_line_list) >= 2
                                            if len(l4_new_line_list) > 0:
                                                con2_2 = l4_new_line_list[0]['start_price'] > l4_new_line_list[0][
                                                    'end_price']
                                    if len(l4_new_zs_list) > 0 and len(l4_break_lines) > 0:
                                        l4_last_zs = l4_new_zs_list[0]
                                        print('l4_last_zs:', l4_last_zs)
                                        print('first break line:', l4_break_lines[-1])
                                        con3 = str_to_date(l4_last_zs['start_time']) <= str_to_date(
                                            l4_break_lines[-1]['start_time']) <= str_to_date(l4_last_zs['end_time'])
                                    con2 = con2_1 and con2_2
                                    print('filter_l4 con1:', con1, 'con2_1:', con2_1, 'con2_2:', con2_2, 'con3:', con3)
                                    if con1 and con2 and con3:
                                        filter_l4_signal = l4_signal
                                print('filter_l3_signal:', filter_l3_signal, 'filter_l4_signal:', filter_l4_signal)
                                if filter_l3_signal != '' or filter_l4_signal != '':
                                    create_stock_universe_item(code=str(code), date=str(date),
                                                               filterMode=str(filter_mode),
                                                               supportPrice=str(l2_support_price),
                                                               tradePrice=str(dfl2['close'].values[-1]),
                                                               tradeTime=str(dfl2['trade_time'].values[-1]),
                                                               l1freq=str(freq_l1),
                                                               l2freq=str(freq_l2), l2signal=str(l2_signal),
                                                               l3freq=str(freq_l3), l1type=str(type_l1),
                                                               l2GrowLineSize=(str(len(new_line_list))),
                                                               l2GrowZSSize=str(len(new_zs_list)),
                                                               l3signal=str(filter_l3_signal),
                                                               l4signal=str(filter_l4_signal),
                                                               l2areasignal=str(l2_area_signal),
                                                               breakLines=str(len(break_lines)),
                                                               macdNearZeroType=str(macd_freq),
                                                               downRate=str(down_date),
                                                               growLines=str(len(grow_lines))
                                                               )

            elif filter_mode == 'daily':
                print('daily start::')
                # is_first_near_zero_macd_day,is_macd_near_zero_day = calculate_is_near_first_macd_up_cycle(code=code,startDate=str_to_date5(l1_line['start_time']),endDate=date)
                macd_freq = 'D'
                if freq_l1 == '15min':
                    macd_freq = '60min'
                # is_macd_near_zero_day = calculate_is_macd_near_zero(stock_code=code,date=date,freq=macd_freq)
                if True:

                    dfl1 = tsds.getStockInfoFreqCacheWrapper(code=code,
                                                 startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                                 endDate=tsds.formatDateTS(date), freq=freq_l1,savedPath=savedPath)
                    dfl2 = tsds.getStockInfoFreqCacheWrapper(code=code, startDate=tsds.getStartByEdate2(
                        tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date), freq=freq_l2,savedPath=savedPath)
                    if True:
                        new_line_list, new_zs_list, l2_signal, l2_same_trend, l2_support_price,l2_area_signal,break_lines,grow_lines,l2_pre_up_grow_lines = analysis_zss_lines(
                            code=code, date=date, freq_l1=freq_l1, freq_l2=freq_l2, dfl1=dfl1, dfl2=dfl2,filter_mode=filter_mode,pre_trade_date=pre_trade_date)
                        if len(l2_pre_up_grow_lines) < 3:
                            print(
                                'NOT SAME  LEVEL L2...........................................................................',
                                code, freq_l1, freq_l2)
                            add_qjt_check_record(code=code, date=date, l1freq=freq_l1, l2freq=freq_l2, l3freq=freq_l3,
                                                 filterMode=filter_mode)
                            continue
                        con1 = len(new_line_list) >=3
                        con2 = l2_signal in('seg_buy','buy1','buy2','l2_new_up_buy','l2_up_growing_buy')  or l2_area_signal in('pz_down_bc','trend_down_bc')
                        if con1 and con2:
                            is_macd_near_zero_day,macd_zero_type = calculate_is_macd_near_zero(stock_code=code,date=date,freq=macd_freq)
                            z_num = cal_macd_z_num(stock_code=code,start_date=tsds.formatDate3(l1_line['start_time']),end_date=tsds.formatDate3(l1_line['end_time']))
                            filter_l3_signal = ''
                            filter_l4_signal = ''
                            if freq_l3 != '':
                                dfl3 = tsds.getStockInfoFreqCacheWrapper(code=code, startDate=tsds.getStartByEdate2(
                                    tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date),
                                                                         freq=freq_l3, savedPath=savedPath)
                                l3_new_line_list, l3_new_zs_list, l3_signal, l3_same_trend, l3_support_price, l3_area_signal, l3_break_lines,l3_grow_lines,l3_pre_up_grow_lines = analysis_zss_lines(
                                    code=code, date=date, freq_l1=freq_l2, freq_l2=freq_l3, dfl1=dfl2, dfl2=dfl3,
                                    filter_mode=filter_mode, pre_trade_date=pre_trade_date)
                                filter_l3_signal = l3_signal
                                # con1 = l3_signal in ('seg_buy','buy2','buy3')
                                # con2_1 = False
                                # con2_2 = False
                                # if len(new_line_list) > 0:
                                #     if new_line_list[0]['start_price'] > new_line_list[0]['end_price']:
                                #         if len(l3_break_lines) > 0:
                                #             con2_2 = l3_break_lines[0]['start_price'] > l3_break_lines[0]['end_price']
                                #         con2_1 = len(l3_break_lines) == 2
                                #
                                #     else:
                                #         con2_1 = len(l3_new_line_list) == 2
                                #         if len(l3_new_line_list) > 0:
                                #             con2_2 = l3_new_line_list[0]['start_price'] > l3_new_line_list[0]['end_price']
                                # con2 = con2_1 and con2_2
                                # print('filter_l3 con1:',con1,'con2_1:',con2_1,'con2_2:',con2_2)
                                # if con1 and con2:
                                #     filter_l3_signal = l3_signal
                            if freq_l4 != '':
                                dfl4 = tsds.getStockInfoFreqCacheWrapper(code=code, startDate=tsds.getStartByEdate2(
                                    tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date),
                                                                         freq=freq_l4, savedPath=savedPath)
                                l4_new_line_list, l4_new_zs_list, l4_signal, l4_same_trend, l4_support_price, l4_area_signal, l4_break_lines,l4_grow_lines,l4_pre_up_grow_lines = analysis_zss_lines(
                                    code=code, date=date, freq_l1=freq_l2, freq_l2=freq_l3, dfl1=dfl2, dfl2=dfl4,
                                    filter_mode=filter_mode, pre_trade_date=pre_trade_date)
                                filter_l4_signal = l4_signal
                                # con1 = l4_signal in ('seg_buy', 'buy2', 'buy3')
                                # con2_1 = False
                                # con2_2 = False
                                # con3 = False
                                # if len(new_line_list) > 0 and len(l4_break_lines) > 0:
                                #     if new_line_list[0]['start_price'] > new_line_list[0]['end_price']:
                                #         con2_1 = len(l4_break_lines) >= 2
                                #         con2_2 = l4_break_lines[0]['start_price'] > l4_break_lines[0]['end_price']
                                #     else:
                                #         con2_1 = len(l4_new_line_list) >= 2
                                #         if len(l4_new_line_list) > 0:
                                #             con2_2 = l4_new_line_list[0]['start_price'] > l4_new_line_list[0]['end_price']
                                # if len(l4_new_zs_list) > 0 and len(l4_break_lines) > 0:
                                #     l4_last_zs = l4_new_zs_list[0]
                                #     print('l4_last_zs:',l4_last_zs)
                                #     print('first break line:',l4_break_lines[-1])
                                #     con3 = str_to_date(l4_last_zs['start_time']) <= str_to_date(l4_break_lines[-1]['start_time']) <= str_to_date(l4_last_zs['end_time'])
                                # con2 = con2_1 and con2_2
                                # print('filter_l4 con1:', con1, 'con2_1:', con2_1, 'con2_2:', con2_2,'con3:',con3)
                                # if con1 and con2 and con3:
                                #     filter_l4_signal = l4_signal
                            print('filter_l3_signal:',filter_l3_signal,'filter_l4_signal:',filter_l4_signal)
                            # if len(break_lines) == 1:
                            create_stock_universe_item(code=str(code), date=str(date), filterMode=str(filter_mode),
                                                       supportPrice=str(l2_support_price),
                                                       tradePrice=str(dfl2['close'].values[-1]),
                                                       tradeTime=str(dfl2['trade_time'].values[-1]),
                                                       l1freq=str(freq_l1),
                                                       l2freq=str(freq_l2), l2signal=str(l2_signal),
                                                       l3freq=str(freq_l3), l1type=str(type_l1),
                                                       l2GrowLineSize=(str(len(new_line_list))),
                                                       l2GrowZSSize=str(len(new_zs_list)),
                                                       l3signal=str(filter_l3_signal),
                                                       l4signal=str(filter_l4_signal),
                                                       l2areasignal=str(l2_area_signal),
                                                       breakLines=str(len(break_lines)),
                                                       macdNearZeroType=str(macd_freq),
                                                       downRate=str(down_date),
                                                       growLines=str(len(grow_lines)),
                                                       macdNearoZeroType2=str(macd_zero_type),
                                                       ismacdNearZero=str(is_macd_near_zero_day),
                                                       znum=str(z_num)
                                                       )

            elif filter_mode == 'real':
                cur_recycle_index = cal_current_time_last_cycle_index()
                # cur_recycle_index = i + 1
                print('cur_recycle_index:', cur_recycle_index)
                l1_p1 = int((cur_recycle_index) / 4)
                l1_p2_1 = (cur_recycle_index) % 4
                print('l1_p1:', l1_p1, 'l1_p2_1:', l1_p2_1)
                if l1_p2_1 == 0:
                    if l1_p1 == 0:
                        l1_index = l1_p1 + 1
                    else:
                        l1_index = l1_p1
                else:
                    l1_index = l1_p1 + 1
                l2_index = cur_recycle_index
                l3_index = cur_recycle_index * 3
                l4_index = cur_recycle_index * 3 * 5
                # is_first_near_zero_macd,is_macd_near_zero = calculate_is_near_first_macd_up_cycle(code=code,startDate=str_to_date5(l1_line['start_time']),endDate=date)
                macd_freq = 'D'
                if freq_l1 == '15min':
                    macd_freq = '60min'
                is_macd_near_zero_day = calculate_is_macd_near_zero(stock_code=code, date=date, freq=macd_freq)
                if is_macd_near_zero_day:
                    # 计算l2 macd
                    dfl1 = tsds.getStockInfoFreqCacheWrapper(code=code,
                                                 startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                                 endDate=tsds.formatDateTS(date), freq=freq_l1,savedPath=savedPath)
                    last_date_df_l1 = eshy.get_code_k_line(stockcode=code, freq=freq_l1)

                    if len(last_date_df_l1) >= l1_index - 1:
                        last_date_df_l1 = last_date_df_l1.head(l1_index)

                    dfl1 = pd.concat([dfl1, last_date_df_l1],ignore_index=True)

                    dfl2 = tsds.getStockInfoFreqCacheWrapper(code=code, startDate=tsds.getStartByEdate2(
                        tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date), freq=freq_l2,savedPath=savedPath)
                    last_date_df_l2 = eshy.get_code_k_line(stockcode=code, freq=freq_l2)
                    if len(last_date_df_l2) >= l2_index - 1:
                        last_date_df_l2 = last_date_df_l2.head(l2_index)

                    dfl2 = pd.concat([dfl2, last_date_df_l2], ignore_index=True)

                    # dfl0 = tsds.getStockInfoFreqCacheWrapper(code=code,startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),endDate=tsds.formatDateTS(date),freq=freq_l0,savedPath=savedPath)
                    df_day_l0_current = cook_day_data(dfl2=dfl2, date=tsds.formatDateTS(date))
                    is_macd_near_zero = calculate_macd_near_zero_with_dates2(stock_code=code, date=date, freq='D',
                                                                             df_temp=df_day_l0_current)
                    if is_macd_near_zero:
                        new_line_list, new_zs_list, l2_signal, l2_same_trend, l2_support_price,l2_area_signal,break_lines,grow_lines,pre_up_grow_lines = analysis_zss_lines(
                            code=code, date=date, freq_l1=freq_l1, freq_l2=freq_l2, dfl1=dfl1, dfl2=dfl2,filter_mode=filter_mode,pre_trade_date=pre_trade_date)
                        print('l2_new_line_list:', len(new_line_list), 'l2_new_zs_list:', len(new_zs_list),
                              'l2_same_trend:', l2_same_trend)

                        con1 = len(new_line_list) >= 3
                        con2 = l2_signal in (
                            'seg_buy', 'buy1', 'buy2', 'l2_new_up_buy', 'l2_up_growing_buy') or l2_area_signal in (
                                   'pz_down_bc', 'trend_down_bc')
                        if con1 and con2:
                            filter_l3_signal = ''
                            filter_l4_signal = ''
                            if freq_l3 != '':
                                dfl3 = tsds.getStockInfoFreqCacheWrapper(code=code, startDate=tsds.getStartByEdate2(
                                    tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date),
                                                                         freq=freq_l3, savedPath=savedPath)
                                last_date_df_l3 = eshy.get_code_k_line(stockcode=code, freq=freq_l3)
                                if len(last_date_df_l3) >= l3_index - 1:
                                    last_date_df_l3 = last_date_df_l3.head(l3_index)

                                dfl3 = pd.concat([dfl3, last_date_df_l3], ignore_index=True)

                                l3_new_line_list, l3_new_zs_list, l3_signal, l3_same_trend, l3_support_price, l3_area_signal, l3_break_lines,l3_grow_lines,l3_pre_up_grow_lines = analysis_zss_lines(
                                    code=code, date=date, freq_l1=freq_l2, freq_l2=freq_l3, dfl1=dfl2, dfl2=dfl3,
                                    filter_mode=filter_mode, pre_trade_date=pre_trade_date)
                                con1 = l3_signal in ('seg_buy', 'buy2', 'buy3')
                                con2_1 = False
                                con2_2 = False
                                if len(new_line_list) > 0:
                                    if new_line_list[0]['start_price'] > new_line_list[0]['end_price']:
                                        con2_1 = len(l3_break_lines) == 2
                                        con2_2 = l3_break_lines[0]['start_price'] > l3_break_lines[0]['end_price']
                                    else:
                                        con2_1 = len(l3_new_line_list) == 2
                                        if len(l3_new_line_list) > 0:
                                            con2_2 = l3_new_line_list[0]['start_price'] > l3_new_line_list[0][
                                                'end_price']
                                con2 = con2_1 and con2_2
                                print('filter_l3 con1:', con1, 'con2_1:', con2_1, 'con2_2:', con2_2)
                                if con1 and con2:
                                    filter_l3_signal = l3_signal
                            if freq_l4 != '':
                                dfl4 = tsds.getStockInfoFreqCacheWrapper(code=code, startDate=tsds.getStartByEdate2(
                                    tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date),
                                                                         freq=freq_l4, savedPath=savedPath)
                                last_date_df_l4 = eshy.get_code_k_line(stockcode=code, freq=freq_l4)
                                if len(last_date_df_l4) >= l4_index - 1:
                                    last_date_df_l4 = last_date_df_l4.head(l4_index)
                                dfl4 = pd.concat([dfl4, last_date_df_l4], ignore_index=True)

                                l4_new_line_list, l4_new_zs_list, l4_signal, l4_same_trend, l4_support_price, l4_area_signal, l4_break_lines,l4_grow_lines,l4_pre_up_grow_lines = analysis_zss_lines(
                                    code=code, date=date, freq_l1=freq_l2, freq_l2=freq_l3, dfl1=dfl2, dfl2=dfl4,
                                    filter_mode=filter_mode, pre_trade_date=pre_trade_date)
                                con1 = l4_signal in ('seg_buy', 'buy2', 'buy3')
                                con2_1 = False
                                con2_2 = False
                                con3 = False
                                if len(new_line_list) > 0 and len(l4_break_lines) > 0:
                                    if new_line_list[0]['start_price'] > new_line_list[0]['end_price']:
                                        con2_1 = len(l4_break_lines) >= 2
                                        con2_2 = l4_break_lines[0]['start_price'] > l4_break_lines[0]['end_price']
                                    else:
                                        con2_1 = len(l4_new_line_list) >= 2
                                        if len(l4_new_line_list) > 0:
                                            con2_2 = l4_new_line_list[0]['start_price'] > l4_new_line_list[0][
                                                'end_price']
                                if len(l4_new_zs_list) > 0 and len(l4_break_lines) > 0:
                                    l4_last_zs = l4_new_zs_list[0]
                                    print('l4_last_zs:', l4_last_zs)
                                    print('first break line:', l4_break_lines[-1])
                                    con3 = str_to_date(l4_last_zs['start_time']) <= str_to_date(
                                        l4_break_lines[-1]['start_time']) <= str_to_date(l4_last_zs['end_time'])
                                con2 = con2_1 and con2_2
                                print('filter_l4 con1:', con1, 'con2_1:', con2_1, 'con2_2:', con2_2, 'con3:', con3)
                                if con1 and con2 and con3:
                                    filter_l4_signal = l4_signal
                            print('filter_l3_signal:', filter_l3_signal, 'filter_l4_signal:', filter_l4_signal)
                            if filter_l3_signal != '' or filter_l4_signal != '':
                                create_stock_universe_item(code=str(code), date=str(date),
                                                           filterMode=str(filter_mode),
                                                           supportPrice=str(l2_support_price),
                                                           tradePrice=str(dfl2['close'].values[-1]),
                                                           tradeTime=str(dfl2['trade_time'].values[-1]),
                                                           l1freq=str(freq_l1),
                                                           l2freq=str(freq_l2), l2signal=str(l2_signal),
                                                           l3freq=str(freq_l3), l1type=str(type_l1),
                                                           l2GrowLineSize=(str(len(new_line_list))),
                                                           l2GrowZSSize=str(len(new_zs_list)),
                                                           l3signal=str(filter_l3_signal),
                                                           l4signal=str(filter_l4_signal),
                                                           l2areasignal=str(l2_area_signal),
                                                           breakLines=str(len(break_lines)),
                                                           macdNearZeroType=str(macd_freq),
                                                           downRate=str(down_date),
                                                           growLines=str(len(grow_lines))
                                                           )
            add_qjt_check_record(code=code,date=date,l1freq=freq_l1,l2freq=freq_l2,l3freq=freq_l3,filterMode=filter_mode)
        except Exception as e:
            # print('1111111222222222222222222222222222:',e)
            traceback.print_exc()
            continue

def cook_buy_list(l1_buy_list):
    l1signal = ''
    if len(l1_buy_list) >= 0:
        for bl in l1_buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            l1signal = bl['subType']
        print('l1_buy_type_1:', l1signal)
        if l1signal == '':
            for bl in l1_buy_list:
                l1signal = bl['subType']
        print('l1_buy_type_2:', l1signal)
        return l1signal

def cal_up_line_same_level_bu(l1_lines,new_l2_lines,freq_l1,freq_l2):
    index = -1
    new_line_list = []
    l1_last_line = l1_lines[-2]
    if freq_l1 == 'D':
        l1_line_start_datets = str_to_date3(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date3(l1_last_line['end_time'])
    else:
        l1_line_start_datets = str_to_date(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date(l1_last_line['end_time'])
    while True:
        if abs(index) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_start_datets >= l1_line_start_datets and line_end_datets <= l1_line_end_datets:
            new_line_list.append(line)
            if abs(index) < len(new_l2_lines):
                pre_line = new_l2_lines[index - 1]
                pre_line_start_datets = str_to_date(pre_line['start_time'])
                pre_line_end_datets = str_to_date(pre_line['end_time'])
                if pre_line_start_datets < l1_line_start_datets and pre_line_end_datets > l1_line_start_datets:
                    print('cook start line:', '111111111111111111111111111111')
                    if l1_last_line['start_price'] < l1_last_line['end_price'] and pre_line['start_price'] < pre_line[
                        'end_price']:
                        print('cook start line:', '3333333333333333333333333333333')
                        new_line_list.append(pre_line)
                    elif l1_last_line['start_price'] > l1_last_line['end_price'] and pre_line['start_price'] > pre_line[
                        'end_price']:
                        print('cook start line:', '3333333333333333333333333333333333333')
                        new_line_list.append(pre_line)
                    break
        index = index - 1

    print('cook pre up <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<new_line_list_1 freq:', freq_l2, len(new_line_list))
    return  new_line_list

def cal_up_line_same_level(l1_lines, new_l2_lines, freq_l1, freq_l2):
    index = -1
    new_line_list = []

    # 获取 l1_lines 中的倒数第二条线
    l1_last_line = l1_lines[-2]

    # 根据频率将 l1_last_line 的开始和结束时间转换为日期时间对象
    if freq_l1 == 'D':
        l1_line_start_datets = str_to_date3(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date3(l1_last_line['end_time'])
    else:
        l1_line_start_datets = str_to_date(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date(l1_last_line['end_time'])

    print('L1线起始时间:', l1_last_line['start_time'], 'L1线结束时间:', l1_last_line['end_time'])

    while True:
        # 如果索引超过 new_l2_lines 的长度，则退出循环
        if abs(index) >= len(new_l2_lines):
            break

        # 获取 new_l2_lines 中的当前线
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])

        print('L2线起始时间:', line['start_time'], 'L2线结束时间:', line['end_time'])

        # 检查当前线是否在 l1_last_line 的时间范围内或与其边界重叠
        if line_start_datets <= l1_line_end_datets and line_end_datets >= l1_line_start_datets:
            if line_end_datets <= l1_line_end_datets:
                new_line_list.append(line)

            # 检查前一条线是否需要添加到 new_line_list
            if abs(index) < len(new_l2_lines):
                pre_line = new_l2_lines[index - 1]
                pre_line_start_datets = str_to_date(pre_line['start_time'])
                pre_line_end_datets = str_to_date(pre_line['end_time'])

                # 如果前一条线的时间与 l1_last_line 的起始时间有重叠
                if pre_line_start_datets < l1_line_start_datets and pre_line_end_datets > l1_line_start_datets:
                    print('处理起始线重叠')

                    # 检查价格条件以添加前一条线
                    if (l1_last_line['start_price'] < l1_last_line['end_price'] and
                        pre_line['start_price'] < pre_line['end_price']):
                        print('基于价格条件1添加线')
                        new_line_list.append(pre_line)
                    elif (l1_last_line['start_price'] > l1_last_line['end_price'] and
                          pre_line['start_price'] > pre_line['end_price']):
                        print('基于价格条件2添加线')
                        new_line_list.append(pre_line)
                    break
        index -= 1

    print('最终新线列表长度:', len(new_line_list), '频率:', freq_l2)
    print('new_line_list:',new_line_list)
    return new_line_list
def analysis_zss_lines(code,date,freq_l1,freq_l2,dfl1,dfl2,filter_mode,pre_trade_date):
    zs_index = -1
    new_zs_list = []
    new_line_list = []
    b_new_line_list = []
    l2signal = ''
    l2areasignal = ''
    l2_same_trend = False
    l2_support_price = 0

    l1_buy_list, l1_zss, l1_lines = w_cl_zs_fx2(code=code, date=date, freq=freq_l1,df=dfl1)
    new_l2_buy_list, new_l2_zss, new_l2_lines = w_cl_zs_fx2(code=code, date=date, freq=freq_l2,df=dfl2)
    pre_l2_buy_list, pre_l2_zss, pre_l2_lines = w_cl_zs_fx(code=code, date=pre_trade_date, freq=freq_l2)
    last_line = l1_lines[-1]
    downRate = round((last_line['start_price'] / last_line['end_price'] - 1) * 100, 2)
    l1_last_line_start_time = str(last_line['start_time'])

    if freq_l1 == 'D':
        l1_compare_date_ts = str_to_date3(l1_last_line_start_time)
    else:
        l1_compare_date_ts = str_to_date(l1_last_line_start_time)

    while True:
        if abs(zs_index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[zs_index])
        print('zs:', zs)
        # zs2 = eval(new_l2_zss[index-1])
        zs_start_datets = str_to_date(zs['start_time'])
        # zs2_start_datets = str_to_date(zs2['start_time'])
        if zs_start_datets >= l1_compare_date_ts:
            new_zs_list.append(zs)
            # zs_start_time = zs['start_time']
            # lindex = -1
            # while True:
            #     if abs(lindex) >= len(new_l2_lines):
            #         break
            #     line = new_l2_lines[lindex]
            #     if line['end_time'] == zs_start_time:
            #         if str_to_date(line['start_time']) > l1_compare_date_ts:
            #             new_zs_list.append(zs)
            #             break
            #     lindex = lindex - 1
        else:
            break

        zs_index = zs_index - 1

    print('new_zs_list:', len(new_zs_list))

    l1_last_line = l1_lines[-1]
    if freq_l1 == 'D':
        l1_line_start_datets = str_to_date3(str(l1_last_line['start_time']))
    else:
        l1_line_start_datets = str_to_date(l1_last_line['start_time'])

    index = -1

    while True:
        if abs(index) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_start_datets >= l1_line_start_datets:
            new_line_list.append(line)
            if abs(index) < len(new_l2_lines):
                pre_line = new_l2_lines[index - 1]
                pre_line_start_datets = str_to_date(pre_line['start_time'])
                pre_line_end_datets = str_to_date(pre_line['end_time'])
                if pre_line_start_datets < l1_line_start_datets and pre_line_end_datets > l1_line_start_datets:
                    print('cook start line:', '111111111111111111111111111111')
                    if l1_last_line['start_price'] < l1_last_line['end_price'] and pre_line['start_price'] < pre_line['end_price']:
                        print('cook start line:', '3333333333333333333333333333333')
                        new_line_list.append(pre_line)
                    elif l1_last_line['start_price'] > l1_last_line['end_price'] and pre_line['start_price'] > pre_line['end_price']:
                        print('cook start line:', '3333333333333333333333333333333333333')
                        new_line_list.append(pre_line)
                    break
        index = index - 1

    print('cook new_line_list_1 freq:',freq_l2, len(new_line_list))
    l2_support_price = l1_last_line['end_price']
    if len(new_line_list) > 0:
        l2_same_trend = str_to_date(l1_last_line['end_time']) >= str_to_date(new_line_list[0]['end_time'])

    grow_lines = find_l1_trend_line_in_l2(dfl1=dfl1,dfl2=dfl2,l1lines=l1_lines,l2lines=new_l2_lines)
    break_lines = find_l1_trend_break_line_in_l2(l2lines=new_line_list)
    pre_up_grow_lines = cal_up_line_same_level(l1_lines,new_l2_lines,freq_l1,freq_l2)
    if len(new_l2_buy_list) >= 0:
        for bl in new_l2_buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            l2signal = bl['subType']
        print('buy_type_1:', l2signal)
        if l2signal == '':
            for bl in new_l2_buy_list:
                l2signal = bl['subType']
        print('buy_type_2:', l2signal)
    # if l2signal == 'seg_buy':
    #     if new_l2_lines[-1]['end_price'] > new_l2_lines[-3]['end_price']:
    #         l2signal = ''
    is_leave_zs,bc_txt = cal_stock_pz_bc_leave_zs_2(code=code,date=date,freq=freq_l2,df=dfl2)
    trend_bc_txt = cal_stock_trend_bc2(code=code,date=date,freq=freq_l2,df=dfl2)
    l2areasignal = bc_txt + trend_bc_txt
    # buy1 buy2 seg_buy
    #转折形成中枢
    if pre_l2_lines[-1]['start_price'] > pre_l2_lines[-1]['end_price'] and new_l2_lines[-1]['start_price'] < new_l2_lines[-1]['end_price']:
        l2signal = 'l2_new_up_buy'
    if str_to_date(pre_l2_lines[-1]['start_time']) == str_to_date(new_l2_lines[-1]['start_time']) and new_l2_lines[-1]['start_price'] < new_l2_lines[-1]['end_price']:
        l2signal = 'l2_up_growing_buy'
    return new_line_list,new_zs_list,l2signal,l2_same_trend,l2_support_price,l2areasignal,break_lines,grow_lines,pre_up_grow_lines



def find_l1_trend_break_line_in_l2(l2lines):
    l2lines  = l2lines[::-1]
    print('l2_lines:',l2lines)
    break_lines = []
    if len(l2lines) == 0:
        return break_lines
    break_line = None
    break_index = -1
    up_lines = []
    l2_index = 0
    while True:
        if abs(l2_index) == len(l2lines):
            break
        line = l2lines[l2_index]
        if line['start_price'] < line['end_price']:
            up_lines.append(line)
        l2_index = l2_index + 1
    print('up_lines:',up_lines)

    l2_up_index = 0
    if len(up_lines) > 0:
        while True:
            if abs(l2_up_index) + 1 == len(up_lines):
                break
            up_line = up_lines[l2_up_index]
            next_up_line = up_lines[l2_up_index + 1]
            if next_up_line['end_price'] > up_line['end_price']:
                break_index = l2_up_index + 1
                break_line = next_up_line
                break
            l2_up_index = l2_up_index + 1

    print('break_line:',break_line,'break_index:',break_index)

    last_line = l2lines[-1]
    if break_index != -1:
        if last_line['start_price'] == break_line['start_price'] and last_line['end_price'] == break_line['end_price']:
            break_lines.append(break_line)
    return break_lines


def find_l1_trend_line_in_l2(dfl1,dfl2,l1lines,l2lines):
    dfl22 = dfl2.copy()
    break_lines = []
    l1_last_line = l1lines[-1]
    l1_last_line_start_time = l1_last_line['start_time']
    dfl22['trade_time'] = pd.to_datetime(dfl22['trade_time'])
    df_filtered = dfl22[dfl22['trade_time'] >= str_to_date_time(l1_last_line_start_time)]
    min_index = df_filtered['low'].idxmin()
    min_row = df_filtered.loc[min_index]
    print('--------------------------------------------------------------------------------------------------------------min data row:',min_row)
    lowest_close_price_time = min_row['trade_time']
    print('--------------------------------------------------------------------------------------------------------------lowest_close_price_time:',lowest_close_price_time)
    l2_line_end_index  = -1
    l2_b_break_line_index = -1000
    while(True):
        if abs(l2_line_end_index) > len(l2lines):
            break
        line = l2lines[l2_line_end_index]
        if str_to_date_time(line['end_time']) >= lowest_close_price_time > str_to_date_time(line['start_time']):
            if line['start_price'] > line['end_price']:
                l2_b_break_line_index = l2_line_end_index
            else:
                l2_b_break_line_index = l2_line_end_index - 1
            break
        else:
            l2_line_end_index = l2_line_end_index - 1

    print('l2_b_break_line_index:',l2_b_break_line_index)
    if l2_b_break_line_index != -1000:
        b_index = -1
        while(True):
            if b_index == l2_b_break_line_index:
                break
            else:
                break_lines.append(l2lines[b_index])
                b_index = b_index - 1
    print('break_l2_lines_size:',len(break_lines))
    print('break_l2_lines:',break_lines)
    return break_lines


def str_to_date_time(date_str):
    """
    将字符串转换为日期时间戳

    Args:
        date_str (str): 日期字符串，支持两种格式：%Y-%m-%d %H:%M:%S 和 %Y-%m-%d %H:%M

    Returns:
        int: 日期时间戳
    """
    date_str = str(date_str)
    try:
        # 尝试使用第一种格式解析日期字符串
        date_time = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        # 如果第一种格式解析失败，则尝试使用第二种格式
        try:
            date_time = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M")
        except ValueError:
            try:
                date_time = datetime.datetime.strptime(date_str, "%Y%m%d")
            except ValueError:
                # 如果两种格式都解析失败，则抛出异常
                raise ValueError(f"无法解析日期字符串：{date_str}")
    return date_time

def cal_current_time_last_cycle_index():
    print('111')
    cur_recycle_index = 0
    # 获取当前时间
    current_time = datetime.datetime.now()
    # 设置开始时间和结束时间
    start_time = datetime.datetime(year=current_time.year, month=current_time.month, day=current_time.day, hour=9,minute=30)
    end_time = datetime.datetime(year=current_time.year, month=current_time.month, day=current_time.day, hour=15,minute=30)
    # 判断当前时间是否在开始时间和结束时间之间
    if start_time <= current_time <= end_time:
        # 计算当前时间距离开始时间的分钟数
        total_minutes = (current_time - start_time).total_seconds() / 60

        # 计算位置索引
        index = int(total_minutes // 15)
        # 输出位置索引
        print("当前时间的位置索引为：", index)
        cur_recycle_index = index
    else:
        # 当前时间不在开始时间和结束时间之间，输出提示信息
        print("当前时间不在9点至15点之间，无法计算位置索引")
    return cur_recycle_index

def play_t():
    tsds = TSDataSource()
    eshy = ESHangYe()
    freq_l1 = '60min'
    freq_l2 = '15min'
    freq_l3 = '5min'
    freq_l4 = '1min'
    code = '000888.SZ'
    date = '2024-06-12'
    # cur_recycle_index = cal_current_time_last_cycle_index()
    for i in range(0,16):
        cur_recycle_index = i+1
        print('cur_recycle_index:', cur_recycle_index)
        l1_p1 = int((cur_recycle_index)/4)
        l1_p2_1 = (cur_recycle_index) % 4
        print('l1_p1:',l1_p1,'l1_p2_1:',l1_p2_1)
        if l1_p2_1 == 0:
            if l1_p1 == 0:
                l1_index = l1_p1 + 1
            else:
                l1_index = l1_p1
        else:
            l1_index = l1_p1 + 1
        l2_index = cur_recycle_index
        l3_index = cur_recycle_index * 3
        l4_index = cur_recycle_index * 3 * 5

        dfl1 = tsds.getStockInfoFreq(code=code,
                                     startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                     endDate=tsds.formatDateTS(date), freq=freq_l1)
        last_date_df_l1 = eshy.get_code_k_line(stockcode=code, freq=freq_l1)
        if len(last_date_df_l1) >= l1_index-1:
            last_date_df_l1 = last_date_df_l1.head(l1_index)

        dfl1 = pd.concat([dfl1, last_date_df_l1], ignore_index=True)


        time.sleep(5)
        dfl2 = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(
            tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date), freq=freq_l2)
        last_date_df_l2 = eshy.get_code_k_line(stockcode=code, freq=freq_l2)
        if len(last_date_df_l2) >= l2_index-1:
            last_date_df_l2 = last_date_df_l2.head(l2_index)
        dfl2 = pd.concat([dfl2, last_date_df_l2], ignore_index=True)
        time.sleep(5)

        dfl3 = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(
            tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date),
                                     freq=freq_l3)
        last_date_df_l3 = eshy.get_code_k_line(stockcode=code, freq=freq_l3)
        if len(last_date_df_l3) >= l3_index - 1:
            last_date_df_l3 = last_date_df_l3.head(l3_index)
        dfl3 = pd.concat([dfl3, last_date_df_l3], ignore_index=True)

        time.sleep(5)

        dfl4 = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(
            tsds.formatDateTS(date)), endDate=tsds.formatDateTS(date),
                                     freq=freq_l4)
        last_date_df_l4 = eshy.get_code_k_line(stockcode=code, freq=freq_l4)
        if len(last_date_df_l4) >= l4_index - 1:
            last_date_df_l4 = last_date_df_l4.head(l4_index)
        dfl4 = pd.concat([dfl4, last_date_df_l4], ignore_index=True)
        print('l1 trade_time:', dfl1['trade_time'].values[-1])
        print('l2 trade_time:',dfl2['trade_time'].values[-1])
        print('l3 trade_time:', dfl3['trade_time'].values[-1])
        print('l4 trade_time:',dfl4['trade_time'].values[-1])



def analysis_macd_freq(code,date,freq):
    print('1')





def analysis_zss(code, date, freq_l1, freq_l2, freq_l3, freq_l4, pre_trade_date):
    # day_lines, day_zss = cl_zs_fx(code=code, date=l1_date, freq=freq_l2)
    # if len(day_zss) == 0:
    #     return [],False
    # d_zs = eval(day_zss[-1])
    # if d_zs['finished'] == '0':
    #     return [],False

    zs_index = -1
    new_zs_list = []
    new_line_list = []
    # 下上下三段式
    isZSGrowing = False
    isFreqL3Finished = False
    buyType = ''
    macdNearZero = False
    buyType2 = ''
    buyType3 = ''
    macdNearZero2 = False
    l3zsTrend = ''
    downRate = 0

    l1signal = ''
    l2signal = ''
    is_macd_gold_cross = False
    l0_leave_line_fx = ''
    l0_freq = 'D'
    if freq_l1 == 'D':
        l0_freq = 'W'
    if freq_l1 == '60min' or freq_l1 == '30min':
        l0_freq = 'D'
    elif freq_l1 == '15min':
        l0_freq = '60min'
    l0_lines, l0_zss = cl_zs_fx(code=code, date=date, freq=l0_freq)
    if len(l0_zss) > 0 and len(l0_lines) > 1:
        if l0_lines[-1]['start_price'] < l0_lines[-1]['end_price']:
            l0_lines = 'up'
        else:
            l0_lines = 'down'
    l1_buy_list, l1_zss, l1_lines = w_cl_zs_fx(code=code, date=date, freq=freq_l1)

    if len(l1_buy_list) >= 0:
        for bl in l1_buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            l1signal = bl['subType']
        print('l1_buy_type_1:', l1signal)
        if l1signal == '':
            for bl in l1_buy_list:
                l1signal = bl['subType']
        print('l1_buy_type_2:', l1signal)

    # l1_zs = eval(l1_zss[-1])
    # if l1_zs['finished'] == '0':
    #     return new_zs_list, new_line_list, isFreqL3Finished, buyType, buyType2, l3zsTrend, downRate, macdNearZero, macdNearZero2
    last_line = l1_lines[-1]
    downRate = round((last_line['start_price'] / last_line['end_price'] - 1) * 100, 2)
    l1_last_line_start_time = last_line['start_time']
    print('last_line_start_date:', last_line['start_time'])
    if freq_l1 == 'D':
        l1_compare_date_ts = str_to_date3(l1_last_line_start_time)
    else:
        l1_compare_date_ts = str_to_date(l1_last_line_start_time)
    # 查找中枢
    new_l2_buy_list, new_l2_zss, new_l2_lines = w_cl_zs_fx(code=code, date=date, freq=freq_l2)
    pre_l2_buy_list, pre_l2_zss, pre_l2_lines = w_cl_zs_fx(code=code, date=pre_trade_date, freq=freq_l2)

    if len(new_l2_buy_list) >= 0:
        for bl in new_l2_buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            l2signal = bl['subType']
        print('buy_type_1:', l2signal)
        if l2signal == '':
            for bl in new_l2_buy_list:
                l2signal = bl['subType']
        print('buy_type_2:', l2signal)
    # new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)
    if len(new_l2_zss) < 2:
        print('error')

    # try:
    #     pre_check_l2_zs = eval(new_l2_zss[-1])
    #     pre_check_l2_line = new_l2_lines[-1]
    #     con1 = pre_check_l2_zs['finished'] == '1'
    #     con2 = pre_check_l2_line['start_price'] > pre_check_l2_line['end_price']
    #     con3 = pre_check_l2_line['end_price'] <= float(pre_check_l2_zs['zg'])
    #     print('con1:',con1,'con2:',con2,'con3:',con3)
    #     if  con1 or con2 or con3:
    #         return new_zs_list,isFreqL3Finished,buyType,macdNearZero
    # except Exception as e:
    #     print(e)

    while True:
        if abs(zs_index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[zs_index])
        print('zs:', zs)
        # zs2 = eval(new_l2_zss[index-1])
        zs_start_datets = str_to_date(zs['start_time'])
        # zs2_start_datets = str_to_date(zs2['start_time'])
        if zs_start_datets >= l1_compare_date_ts:
            new_zs_list.append(zs)
            # zs_start_time = zs['start_time']
            # lindex = -1
            # while True:
            #     if abs(lindex) >= len(new_l2_lines):
            #         break
            #     line = new_l2_lines[lindex]
            #     if line['end_time'] == zs_start_time:
            #         if str_to_date(line['start_time']) > l1_compare_date_ts:
            #             new_zs_list.append(zs)
            #             break
            #     lindex = lindex - 1
        else:
            break

        zs_index = zs_index - 1

    print('new_zs_list:', len(new_zs_list))

    l1_last_line = l1_lines[-1]
    if freq_l1 == 'D':
        l1_line_start_datets = str_to_date3(l1_last_line['start_time'])
    else:
        l1_line_start_datets = str_to_date(l1_last_line['start_time'])

    index = -1

    while True:
        if abs(index) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_start_datets >= l1_line_start_datets:
            new_line_list.append(line)
            if abs(index) < len(new_l2_lines):
                pre_line = new_l2_lines[index - 1]
                pre_line_start_datets = str_to_date(pre_line['start_time'])
                pre_line_end_datets = str_to_date(pre_line['end_time'])
                if pre_line_start_datets < l1_line_start_datets:
                    new_line_list.append(pre_line)
                    break
        index = index - 1

    print('new_line_list_1:', len(new_line_list))

    if len(new_zs_list) > 0:
        cook_new_line_list = []
        new_last_zs = new_zs_list[0]
        pre_zs = eval(new_l2_zss[-2])
        new_zs_end_time = new_last_zs['end_time']
        for line in new_line_list:
            if str_to_date(line['start_time']) >= str_to_date(new_zs_end_time):
                cook_new_line_list.append(line)
        new_line_list = cook_new_line_list
        new_last_line = new_line_list[0]
        if new_last_line['start_price'] > new_last_line['end_price'] and (
                pre_zs['zg'] > new_last_zs['zg'] and pre_zs['zd'] > new_last_zs['zd']):
            if len(new_line_list) == 1:
                trend_pre_line_index = -int(new_last_zs['size']) - 1
                trend_pre_line = new_l2_lines[trend_pre_line_index]
                print('trend_pre_line', trend_pre_line)
                if trend_pre_line['start_price'] < trend_pre_line['end_price']:
                    trend_pre_line = new_l2_lines[trend_pre_line_index - 1]
                    print('trend_pre_line2', trend_pre_line)
                if seg_force(new_last_line) < seg_force(trend_pre_line) and l2signal == 'buy1':
                    buyType = 'zs_buy1'
                if l2signal == 'buy2':
                    buyType = 'zs_buy2'
                if l2signal == 'seg_buy':
                    buyType = 'zs_inner_seg_buy'
            elif len(new_line_list) == 3:
                if l2signal == 'seg_buy':
                    buyType = 'zs_seg_buy'
        elif new_last_line['start_price'] < new_last_line['end_price'] and (
                pre_zs['zg'] > new_last_zs['zg'] and pre_zs['zd'] > new_last_zs['zd']):
            if len(new_line_list) == 1:
                if seg_force(new_last_line) > seg_force(new_l2_lines[-3]):
                    pre_last_line = pre_l2_lines[-1]
                    if str_to_date(pre_last_line['start_time']) == str_to_date(new_last_line['start_time']):
                        buyType = 'zs_leave_up_growing_buy'
                    else:
                        buyType = 'zs_leave_up_buy'
            elif len(new_line_list) == 2:
                if seg_force(new_last_line) > seg_force(new_l2_lines[-3]):
                    pre_last_line = pre_l2_lines[-1]
                    if str_to_date(pre_last_line['start_time']) == str_to_date(new_last_line['start_time']):
                        buyType = 'zs_below_leave_up_growing_buy'
                    else:
                        buyType = 'zs_below_leave_up_buy'
            elif len(new_line_list) == 4:
                if seg_force(new_last_line) > seg_force(new_l2_lines[-3]):
                    pre_last_line = pre_l2_lines[-1]
                    if str_to_date(pre_last_line['start_time']) == str_to_date(new_last_line['start_time']):
                        buyType = 'zs_below_seg_leave_up_growing_buy'
                    else:
                        buyType = 'zs_below_seg_leave_up_buy'
    elif len(new_line_list) >= 3:
        new_last_line = new_line_list[0]
        if new_last_line['start_price'] > new_last_line['end_price']:
            if seg_force(new_last_line) < seg_force(new_line_list[2]):
                buyType = 'line_seg_buy'
        elif new_last_line['start_price'] < new_last_line['end_price']:
            if seg_force(new_last_line) > seg_force(new_line_list[2]):
                pre_last_line = pre_l2_lines[-1]
                if str_to_date(pre_last_line['start_time']) == str_to_date(new_last_line['start_time']):
                    buyType = 'line_seg_leave_up_growing_buy'
                else:
                    buyType = 'line_seg_leave_up_buy'
    print('||||||||||||||||||||||||||||||||||||||||||||||||||||>>>buy_type:', buyType)
    if buyType != '':
        macdNearZero2, macdNearZero, is_macd_gold_cross, signal_l3, signal_l4 = cal_signals(code=code, date=date,
                                                                                            pre_trade_date=pre_trade_date,
                                                                                            freq_l3=freq_l3,
                                                                                            freq_l4=freq_l4)
        buyType2 = signal_l3
        buyType3 = signal_l4

    return new_zs_list, new_line_list, isFreqL3Finished, buyType, buyType2, buyType3, l3zsTrend, downRate, macdNearZero, macdNearZero2, l2signal, l1signal, is_macd_gold_cross


def cal_signals(code, date, freq_l3, freq_l4, pre_trade_date):
    macdNearZero = False
    macdNearZero2 = False
    signal_l3 = ''
    signal_l4 = ''
    buyType = ''
    buyType2 = ''
    tsds = TSDataSource()
    near_zero_days, near_zero_dates, day2, dates2, gold_cross = calculate_dif_dea_near_zero_with_dates(stock_code=code,
                                                                                                       date=date)
    is_macd_gold_cross = gold_cross
    print('stock:', code, 'near_zero_dates:', near_zero_dates, 'pre_trade_date:', pre_trade_date)
    if len(near_zero_dates) > 0 and near_zero_dates[-1] == tsds.formatDateTS(pre_trade_date):
        macdNearZero = True

    if len(dates2) > 0 and dates2[-1] == tsds.formatDateTS(pre_trade_date):
        macdNearZero2 = True

    if freq_l3 != '':
        buy_list, pro_a, lines = w_cl_zs_fx(code=code, date=date, freq=freq_l3)
        buy_list_pre, pro_a_pre, lines_pre = w_cl_zs_fx(code=code, date=pre_trade_date, freq=freq_l3)
        if len(buy_list) >= 0:
            for bl in buy_list:
                if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                    continue
                buyType = bl['subType']
            print('buy_type_1:', buyType)
            if buyType == '':
                for bl in buy_list:
                    buyType = bl['subType']
            print('buy_type_2:', buyType)
            if buyType == 'buy3':
                signal_l3 = 'buy3'
            if buyType == 'buy2' or buyType == 'buy1':
                if len(pro_a) >= 2:
                    zs1 = eval(pro_a[-1])
                    zs1_pre = eval(pro_a_pre[-1])
                    zs2 = eval(pro_a[-2])
                    l3_last_line = lines[-1]
                    if zs1['zg'] > zs2['zg'] and zs1['zd'] > zs2['zd']:
                        signal_l3 = buyType

            if len(pro_a) >= 2 and signal_l3 == '':
                zs1 = eval(pro_a[-1])
                zs1_pre = eval(pro_a_pre[-1])
                zs2 = eval(pro_a[-2])
                l3_last_line = lines[-1]
                if str_to_date(zs1_pre['start_time']) == str_to_date(zs1['start_time']):
                    if l3_last_line['end_price'] >= float(zs1['zg']):
                        if str_to_date(lines[-3]['start_time']) == str_to_date(zs1['end_time']):
                            if lines[-3]['start_price'] < lines[-3]['end_price'] and lines[-2]['start_price'] > \
                                    lines[-2]['end_price'] and lines[-1]['start_price'] < lines[-1]['end_price']:

                                if lines[-1]['end_price'] >= lines[-3]['end_price']:
                                    if seg_force(lines[-1]) > seg_force(lines[-3]):
                                        signal_l3 = 'buy3_f_bc_higher'
                                else:
                                    if seg_force(lines[-1]) > seg_force(lines[-3]):
                                        signal_l3 = 'buy3_f_bc_lower'
                else:
                    if zs1['zg'] > zs2['zg'] and zs1['dd'] > zs2['dd']:
                        if l3_last_line['start_price'] > l3_last_line['end_price']:
                            if seg_force(lines[-1]) < seg_force(lines[-3]) and str_to_date(lines[-1]['start_time']) == str_to_date(zs1['end_time']):
                                signal_l3 = 'new_zs_up_line_down'
                        else:
                            if seg_force(lines[-1]) > seg_force(lines[-3]) and str_to_date(lines[-1]['start_time']) == str_to_date(zs1['end_time']):
                                signal_l3 = 'new_zs_up_line_up'
                if signal_l3 == '':
                    if str_to_date(lines[-1]['start_time']) == str_to_date(zs1['end_time']):
                        if l3_last_line['start_price'] < l3_last_line['end_price']:
                            if seg_force(lines[-1]) > seg_force(lines[-3]):
                                l3_pre_last_line = lines_pre[-1]
                                if str_to_date(l3_pre_last_line['start_time']) == str_to_date(
                                        l3_pre_last_line['start_time']):
                                    signal_l3 = 'zs_leave_up_growing_buy'
                                else:
                                    signal_l3 = 'zs_leave_up_buy'

    if freq_l4 != '':
        buy_list, pro_a, lines = w_cl_zs_fx(code=code, date=date, freq=freq_l4)
        buy_list_pre, pro_a_pre, lines_pre = w_cl_zs_fx(code=code, date=pre_trade_date, freq=freq_l4)
        if len(buy_list) >= 0:
            for bl in buy_list:
                if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                    continue
                buyType2 = bl['subType']
            print('buy_type_1:', buyType2)
            if buyType2 == '':
                for bl in buy_list:
                    buyType2 = bl['subType']
            print('buy_type_2:', buyType2)
            if buyType2 == 'buy3':
                signal_l4 = 'buy3'

            if buyType == 'buy2' or buyType == 'buy1':
                if len(pro_a) >= 2:
                    zs1 = eval(pro_a[-1])
                    zs2 = eval(pro_a[-2])
                    if zs1['zg'] > zs2['zg'] and zs1['zd'] > zs2['zd']:
                        signal_l4 = buyType
            if len(pro_a) >= 2 and signal_l4 == '':
                zs1 = eval(pro_a[-1])
                zs1_pre = eval(pro_a_pre[-1])
                zs2 = eval(pro_a[-2])
                l3_last_line = lines[-1]
                if str_to_date(zs1_pre['start_time']) == str_to_date(zs1['start_time']):
                    if str_to_date(lines[-3]['start_time']) == str_to_date(zs1['end_time']):
                        if lines[-3]['start_price'] < lines[-3]['end_price'] and lines[-2]['start_price'] > lines[-2][
                            'end_price'] and lines[-1]['start_price'] < lines[-1]['end_price']:
                            if lines[-1]['end_price'] >= lines[-3]['end_price']:
                                if seg_force(lines[-1]) > seg_force(lines[-3]):
                                    signal_l4 = 'buy3_f_bc_higher'
                            else:
                                if seg_force(lines[-1]) > seg_force(lines[-3]):
                                    signal_l4 = 'buy3_f_bc_lower'
                else:
                    if zs1['zg'] > zs2['zg'] and zs1['dd'] > zs2['dd']:
                        if l3_last_line['start_price'] > l3_last_line['end_price']:
                            if seg_force(lines[-1]) < seg_force(lines[-3]) and str_to_date(lines[-1]['start_time']) == str_to_date(zs1['end_time']):
                                signal_l4 = 'new_zs_up_line_down'
                        else:
                            if seg_force(lines[-1]) > seg_force(lines[-3]) and str_to_date(lines[-1]['start_time']) == str_to_date(zs1['end_time']):
                                signal_l4 = 'new_zs_up_line_up'
                if signal_l4 == '':
                    if str_to_date(lines[-1]['start_time']) == str_to_date(zs1['end_time']):
                        if l3_last_line['start_price'] < l3_last_line['end_price']:
                            if seg_force(lines[-1]) > seg_force(lines[-3]):
                                l3_pre_last_line = lines_pre[-1]
                                if str_to_date(l3_pre_last_line['start_time']) == str_to_date(
                                        l3_pre_last_line['start_time']):
                                    signal_l4 = 'zs_leave_up_growing_buy'
                                else:
                                    signal_l4 = 'zs_leave_up_buy'
    print('signal_l3:', signal_l3, 'signal_l4:', signal_l4)
    return macdNearZero2, macdNearZero, gold_cross, signal_l3, signal_l4


def analysis_zoushi(code, date, freq_l1, freq_l2, pre_trade_date):
    # day_lines, day_zss = cl_zs_fx(code=code, date=l1_date, freq=freq_l2)
    # if len(day_zss) == 0:
    #     return [],False
    # d_zs = eval(day_zss[-1])
    # if d_zs['finished'] == '0':
    #     return [],False

    l1_lines, l1_zss = cl_zs_fx(code=code, date=date, freq=freq_l1)
    last_line = l1_lines[-1]
    downRate = round((last_line['start_price'] / last_line['end_price'] - 1) * 100, 2)
    l1_last_line_start_time = last_line['start_time']
    print('last_line_start_date:', last_line['start_time'])
    if freq_l1 == 'D':
        l1_compare_date_ts = str_to_date3(l1_last_line_start_time)
    else:
        l1_compare_date_ts = str_to_date(l1_last_line_start_time)
    # 查找中枢
    new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)
    if len(new_l2_zss) < 2:
        print('error')

    zs_index = -1
    new_zs_list = []

    # 下上下三段式
    isZSGrowing = False
    isFreqL3Finished = False
    buyType = ''
    macdNearZero = False
    buyType2 = ''
    macdNearZero2 = False

    # try:
    #     pre_check_l2_zs = eval(new_l2_zss[-1])
    #     pre_check_l2_line = new_l2_lines[-1]
    #     con1 = pre_check_l2_zs['finished'] == '1'
    #     con2 = pre_check_l2_line['start_price'] > pre_check_l2_line['end_price']
    #     con3 = pre_check_l2_line['end_price'] <= float(pre_check_l2_zs['zg'])
    #     print('con1:',con1,'con2:',con2,'con3:',con3)
    #     if  con1 or con2 or con3:
    #         return new_zs_list,isFreqL3Finished,buyType,macdNearZero
    # except Exception as e:
    #     print(e)

    while True:
        if abs(zs_index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[zs_index])
        print('zs:', zs)
        # zs2 = eval(new_l2_zss[index-1])
        zs_start_datets = str_to_date(zs['start_time'])
        # zs2_start_datets = str_to_date(zs2['start_time'])
        if zs_start_datets >= l1_compare_date_ts:
            new_zs_list.append(zs)
            # zs_start_time = zs['start_time']
            # lindex = -1
            # while True:
            #     if abs(lindex) >= len(new_l2_lines):
            #         break
            #     line = new_l2_lines[lindex]
            #     if line['end_time'] == zs_start_time:
            #         if str_to_date(line['start_time']) > l1_compare_date_ts:
            #             new_zs_list.append(zs)
            #             break
            #     lindex = lindex - 1
        else:
            break

        zs_index = zs_index - 1

    print('new_zs_list:', len(new_zs_list))

    l1_last_line = l1_lines[-1]
    print('l1_last_line_start_time:', l1_last_line['start_time'])
    l1_line_start_datets = str_to_date(l1_last_line['start_time'])

    index = -1
    new_line_list = []

    while True:
        if abs(index) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        print('line_start_time', line['start_time'])
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_start_datets >= l1_line_start_datets:
            new_line_list.append(line)
            if abs(index) < len(new_l2_lines):
                pre_line = new_l2_lines[index - 1]
                pre_line_start_datets = str_to_date(pre_line['start_time'])
                pre_line_end_datets = str_to_date(pre_line['end_time'])
                if pre_line_start_datets < l1_line_start_datets:
                    new_line_list.append(pre_line)
                    break
        index = index - 1

    print('new_line_list_1:', len(new_line_list))

    if len(new_zs_list) > 0:
        cook_new_line_list = []
        new_last_zs = new_zs_list[0]
        new_zs_end_time = new_last_zs['end_time']
        for line in new_line_list:
            if str_to_date(line['start_time']) >= str_to_date(new_zs_end_time):
                cook_new_line_list.append(line)
        new_line_list = cook_new_line_list
    print('new_line_list_2:', len(new_line_list))
    expand_zs_list = []
    if len(new_zs_list) == 0 and len(new_line_list) > 1:
        n_last_line = new_line_list[0]
        n_last_zs = eval(new_l2_zss[-1])
        print('n_last_line_start_time:', n_last_line['start_time'])
        print('n_last_zs_end_time:', n_last_zs['end_time'])
        if n_last_line['start_time'] == n_last_zs['end_time']:
            expand_zs_list.append(n_last_zs)

    return new_zs_list, new_line_list, expand_zs_list, new_l2_lines[-1]


def is_zhoushi_finish(code, date, freq_l1, freq_l2, pre_trade_date, freq_level):
    new_zs_list, new_line_list, expand_zs_list, l2_last_line = analysis_zoushi(code=code, date=date, freq_l1=freq_l1,
                                                                               freq_l2=freq_l2,
                                                                               pre_trade_date=pre_trade_date)
    if freq_level == 1:
        if l2_last_line['start_price'] < l2_last_line['end_price']:
            return False

    if freq_level == 3:
        if len(new_zs_list) > 0 and len(new_line_list) == 1:
            return True
        else:
            if len(new_line_list) >= 3 and len(expand_zs_list) > 0:
                return True
    else:
        if len(new_line_list) >= 3 or (len(new_zs_list) > 0 and len(new_line_list) == 1):
            return True
        else:
            return False
    return False


def analysis_zoushi_wm(code, date, pre_trade_date):
    freqs = [['60min', '15min'], ['15min', '5min'], ['5min', '1min']]
    is_gg1_wm = is_zhoushi_finish(code=code, date=date, freq_l1=freqs[0][0], freq_l2=freqs[0][1],
                                  pre_trade_date=pre_trade_date, freq_level=1)
    print('code:', code, 'is_gg1_wm:', is_gg1_wm)
    if not is_gg1_wm:
        return False

    is_gg2_wm = is_zhoushi_finish(code=code, date=date, freq_l1=freqs[1][0], freq_l2=freqs[1][1],
                                  pre_trade_date=pre_trade_date, freq_level=2)
    print('code:', code, 'is_gg2_wm:', is_gg2_wm)
    if not is_gg2_wm:
        return False

    is_gg3_wm = is_zhoushi_finish(code=code, date=date, freq_l1=freqs[2][0], freq_l2=freqs[2][1],
                                  pre_trade_date=pre_trade_date, freq_level=3)

    print('code:', code, 'is_gg3_wm:', is_gg3_wm)
    if not is_gg3_wm:
        return False

    print('code:', code, 'is_code_wm:', is_gg1_wm and is_gg2_wm and is_gg3_wm)
    if is_gg1_wm and is_gg2_wm and is_gg3_wm:
        return True
    else:
        return False


# 次级别产生下上下 代表完成
def analysis_lines(code, date, freq_l1, freq_l2, freq_l3, pre_trade_date):
    # day_lines, day_zss = cl_zs_fx(code=code, date=l1_date, freq=freq_l2)
    # if len(day_zss) == 0:
    #     return [], False
    # d_zs = eval(day_zss[-1])
    # if d_zs['finished'] == '0':
    #     return [], False

    l1_lines, l1_zss = cl_zs_fx(code=code, date=date, freq=freq_l1)
    l1_last_line = l1_lines[-1]
    downRate = round((l1_last_line['start_price'] / l1_last_line['end_price'] - 1) * 100, 2)

    l1_line_start_datets = str_to_date(l1_last_line['start_time'])
    l1_line_end_datets = str_to_date(l1_last_line['end_time'])
    print('l1_last_line_start_time:', l1_last_line['start_time'], 'l1_last_line_end_time:', l1_last_line['end_time'])

    # 查找次级别线段
    new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)

    index = -1
    new_line_list = []

    while True:
        if abs(index) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_start_datets >= l1_line_start_datets:
            new_line_list.append(line)
            if abs(index) < len(new_l2_lines):
                pre_line = new_l2_lines[index - 1]
                pre_line_start_datets = str_to_date(pre_line['start_time'])
                pre_line_end_datets = str_to_date(pre_line['end_time'])
                if pre_line_start_datets < l1_line_start_datets:
                    new_line_list.append(pre_line)
                    break
        index = index - 1

    print('new_line_list:', new_line_list)
    # 下上下三段式
    isZSGrowing = False
    isFreqL3Finished = False
    buyType = ''
    macdNearZero = False
    if len(new_line_list) >= 3:
        line_down_con = new_l2_lines[-1]['start_price'] > new_l2_lines[-1]['end_price']
        line_up_con = new_l2_lines[-2]['start_price'] < new_l2_lines[-2]['end_price']
        line_down_con2 = new_l2_lines[-3]['start_price'] > new_l2_lines[-3]['end_price']
        l1_line_finishing = line_down_con and line_up_con and line_down_con2
        print('l1_line_finishing:', l1_line_finishing)
        if l1_line_finishing:

            buy_list, pro_a, lines = w_cl_zs_fx(code=code, date=date, freq=freq_l3)
            # new_l3_lines, new_l3_zss = cl_zs_fx(code=code, date=date, freq=freq_l3)
            last_l3_zs = eval(pro_a[-1])
            print(last_l3_zs)
            isFreqL3Finished = last_l3_zs['finished'] == '1'
            print('isFreqL3Finished!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!:',
                  isFreqL3Finished)

            # buy3 将要finish
            # buy1,buy2 finish之后的买点
            if isFreqL3Finished == False:
                if len(pro_a) >= 2:
                    zs1 = eval(pro_a[-1])
                    zs2 = eval(pro_a[-1])
                    if zs1['zg'] > zs2['zg'] and zs1['dd'] > zs2['dd']:
                        isFreqL3Finished = True

            if len(buy_list) >= 0:
                print(
                    '########################################################################################################')
                con1 = False
                for bl in buy_list:
                    if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                        continue
                    buyType = bl['subType']
                print('buy_type_1:', buyType)

                if buyType == '':
                    for bl in buy_list:
                        buyType = bl['subType']
                print('buy_type_2:', buyType)

                if buyType != '':
                    near_zero_days, near_zero_dates = calculate_macd_near_zero_with_dates(stock_code=code, date=date)
                    print('stock:', code, 'near_zero_dates:', near_zero_dates, 'pre_trade_date:', pre_trade_date)
                    if len(near_zero_dates) > 0 and near_zero_dates[-1] == pre_trade_date:
                        macdNearZero = True
    return new_line_list, isFreqL3Finished, buyType, downRate, macdNearZero


def filter_new_zs_stocks(date, freql2):
    filter_stock_arr = []
    tsds = TSDataSource()
    datets = tsds.formatDateTS(date)
    predatets = tsds.getPreTradeDate(datets)
    stockcursor = get_universe_day_stock_list2(date=date, freql2=freql2)
    for sc in stockcursor:
        print('processing :' + sc.code)
        newZS = eval(sc.newZS)
        if len(newZS) == 0:
            continue
        enterLines = eval(sc.enterLines)
        if len(enterLines) == 0:
            trend = 'unknown'
        else:
            zsLastLine = enterLines[0]
            if zsLastLine['start_price'] > zsLastLine['end_price']:
                trend = 'down'
            else:
                trend = 'up'
        lastLine = eval(sc.lastLine)
        if lastLine['start_price'] > lastLine['end_price']:
            lineTrend = 'down'
        else:
            lineTrend = 'up'

        stockcursor2 = get_universe_day_stock_list3(date=tsds.formatDateDB(predatets), code=sc.code, freql2=freql2)
        for sc2 in stockcursor2:
            print('processing2:' + sc2.code)
            newZS2 = eval(sc2.newZS)
            if len(newZS2) + 1 == len(newZS):
                if sc2.code not in filter_stock_arr:
                    filter_stock_arr.append(sc2.code)
                    add_two_level_signal_stock(code=sc2.code, date=date, type=sc2.l1type, freql1=sc2.l1freq,
                                               freql2=sc2.l2freq, zstrendl2=trend, linetrendl2=lineTrend,
                                               l1date=sc.l1date)
    print(filter_stock_arr)


def filter_new_zs_date(date, pre_trade_date,next_trade_date,filter_mode):
    paths = []

    # 清楚缓存
    paths.append('E:\\yq_sd_mock\\')
    paths.append('E:\\yq_sd_daily\\')
    paths.append('E:\\yq_sd_real\\')
    clean_cache_data(paths)

    freq_arr = ['D', '60min', '30min']
    type_arr = ['buy1', 'buy2', 'buy3']
    sub_freq_dict = {}
    sub_freq_dict['D'] = ['60min']
    sub_freq_dict['60min'] = ['15min']
    sub_freq_dict['30min'] = ['5min']
    tsds = TSDataSource()

    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', '1min', 'buy3', pre_trade_date,next_trade_date,filter_mode)
    if filter_mode != 'real':
        for i in range(1, 19):
            un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '60min', '15min', '5min',
                                                                      '1min', 'buy3', pre_trade_date,next_trade_date,filter_mode)
            if un_filter_stock_count == 0:
                break

    # filter_stocks_multiprocess(tsds.formatDateDB(date), '30min', '5min', '1min', '', 'buy3', pre_trade_date,next_trade_date,filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '30min', '5min', '1min',
    #                                                                   '', 'buy3', pre_trade_date,next_trade_date,filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '15min', '5min', '1min', '', 'buy3', pre_trade_date,next_trade_date,filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '15min', '5min', '1min',
    #                                                                   '', 'buy3', pre_trade_date,next_trade_date,filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '30min', '5min', '1min', '', 'buy3', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '30min', '5min', '1min',
    #                                                                   '', 'buy3', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '15min', '5min', '1min', '', 'buy3', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '15min', '5min', '1min',
    #                                                                   '', 'buy3', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', '1min', 'buy2', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '60min', '15min', '5min',
    #                                                                   '1min', 'buy2', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', '1min', 'buy1', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '60min', '15min', '5min',
    #                                                                   '1min', 'buy1', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', '1min', 'seg_buy', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 19):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '60min', '15min', '5min',
    #                                                                   '1min', 'seg_buy', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '30min', '5min', '1min', '', 'buy3', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 9):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '30min', '5min', '1min',
    #                                                                   '', 'buy3', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break


    # filter_stocks_multiprocess(tsds.formatDateDB(date), '15min', '5min', '1min', '', 'buy3', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 9):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '15min', '5min', '1min',
    #                                                                   '', 'buy3', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break

    # filter_stocks_multiprocess(tsds.formatDateDB(date), 'D', '30min', '5min', '1min', 'buy3', pre_trade_date,
    #                            next_trade_date, filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 2):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), 'D', '30min', '5min',
    #                                                                   '1min', 'buy3', pre_trade_date, next_trade_date,
    #                                                                   filter_mode)
    #         if un_filter_stock_count == 0:
    #             break

    # filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', '1min', 'buy2', pre_trade_date,next_trade_date,filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 9):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '60min', '15min', '5min',
    #                                                                   '1min',
    #                                                                   'buy2', pre_trade_date,next_trade_date,filter_mode)
    #         if un_filter_stock_count == 0:
    #             break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', '1min', 'buy1', pre_trade_date,next_trade_date,filter_mode)
    # if filter_mode != 'real':
    #     for i in range(1, 9):
    #         un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), '60min', '15min', '5min',
    #                                                                   '1min',
    #                                                                   'buy1', pre_trade_date,next_trade_date,filter_mode)
    #         if un_filter_stock_count == 0:
    #             break

    # filter_stocks_multiprocess(tsds.formatDateDB(date), 'D', '30min', '5min', '1min', 'buy3', pre_trade_date)
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), 'D', '30min', '5min',
    #                                                               '1min', 'buy3', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), 'D', '30min', '5min', '1min', 'buy2', pre_trade_date)
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), 'D', '30min', '5min',
    #                                                               '1min',
    #                                                               'buy2', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break
    #
    # filter_stocks_multiprocess(tsds.formatDateDB(date), 'D', '30min', '5min', '1min', 'buy1', pre_trade_date)
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process(tsds.formatDateDB(date), 'D', '30min', '5min',
    #                                                               '1min',
    #                                                               'buy1', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break


def clean_cache_data(paths):
    print('clean start.............')
    clean_qjt_check_record()
    for path in paths:
        delete_files(path)
    print('clean end ................')

def delete_files(path):
    """
    删除目录下所有文件

    Args:
        path (str): 目录路径

    Returns:
        None
    """
    for root, _, files in os.walk(path):
        for file in files:
            os.remove(os.path.join(root, file))





def cal_stock_signal(code, date, freq):
    buy_list, pro_a, lines = w_cl_zs_fx(code=code, date=date, freq=freq)
    buyType = ''
    if len(buy_list) >= 0:
        print(
            '########################################################################################################')
        con1 = False
        for bl in buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            buyType = bl['subType']
        print('buy_type_1:', buyType)

        if buyType == '':
            for bl in buy_list:
                buyType = bl['subType']
        print('buy_type_2:', buyType)

        if buyType != '':
            remove_signal_stock(code=code, date=date, freq=freq, type=buyType)
            add_signal_stock(code=code, date=date, freq=freq, type=buyType)


def push_hx_day_stock_list2(date):
    c = get_day_all_hx_list(date=date)
    total_arr = []
    for b in c:
        dict = {}
        dict['code'] = b.code
        dict['clsignal'] = b.clsignal
        dict['clsignal2'] = b.clsignal2
        dict['clsignal3'] = b.clsignal3
        dict['l1type'] = b.l1type
        dict['downRate'] = b.downRate
        total_arr.append(dict)
    print(total_arr)
    push_process_mes('date:' + date, str(total_arr))
    return total_arr


def push_hx_day_stock_list(date, l1type, l1freq, kind):
    kind_txt = ''
    if kind == 0:
        c = get_day_grow_line_list(date=date, l1freq=l1freq, l1type=l1type)
        kind_txt = 'line'
    elif kind == 1:
        kind_txt = 'zs'
        c = get_day_grow_zs_list(date=date, l1freq=l1freq, l1type=l1type)
    else:
        kind_txt = 'zs_line'
        c = get_day_grow_zs_line_list(date=date, l1freq=l1freq, l1type=l1type)

    total_arr = []
    for b in c:
        dict = {}
        dict['code'] = b.code
        dict['l1type'] = b.l1type
        dict['l1freq'] = b.l1type
        dict['downRate'] = b.downRate
        dict['macdNearZero2'] = b.macdNearZero2
        total_arr.append(dict)
    print(total_arr)
    push_process_mes('kind:' + kind_txt + 'date:' + date, str(total_arr))
    return total_arr


def generate_hx_day_stock_list(date):
    t_a = []
    sc = get_universe_day_stock_list(date=date,filterMode='daily',l1freq='60min')
    for s in sc:
        if s.code not in t_a:
            t_a.append(s.code)
    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt)
        f.write('\n')
    f.close()


def filter_stocks_rise(date):
    tsds = TSDataSource()
    curDate = tsds.getCurrentDate()

    if True:
        total_arr = []
        # stock_arr = get_universe_day_stock_macd_list2(date=date, kind='not_grow', freq=freq,type=type)
        # stock_arr = get_universe_day_stock_macd_list2(date=date)
        # stock_arr = get_universe_day_stock_list2(date=date)
        # stock_arr = zero_days_get_universe_day_stock_list2(date=date)
        # stock_arr = v_days_get_universe_day_stock_list2(date=date)
        # stock_arr = get_stock_zbs_point_day_list(date=date)
        stock_arr = get_universe_day_stock_list(date=date,filterMode='daily',l1freq='60min')
        for s in stock_arr:
            if s.code not in total_arr:
                total_arr.append(s.code)
        print(stock_arr)
        es_hy = ESHangYe()
        sort_code_arr = es_hy.getCurrentPriceStockSortedArr2(total_arr)
        up_count = 0
        total_rise = 0
        down_count = 0
        for sca in sort_code_arr:
            if sca[1] >= 0:
                up_count = up_count + 1
            else:
                down_count = down_count + 1
            total_rise = total_rise + sca[1]
        print('上涨：', up_count, '下降', down_count, '收益和：', total_rise)
    else:
        print('1')


# 1min的情况
# buy3
# buy3_like_up
# buy3_two_zs_up
# buy3_like_new_zs
# buy3_like_extend_zs

# 1min buy3
# 5min buy3
def seg_force(seg):
    return 1000 * abs(seg['end_price'] / seg['start_price'] - 1) / (seg['end_index'] - seg['start_index'])



if __name__ == "__main__":
    pd.set_option('display.max_columns', 2500)
    pd.set_option('display.max_rows', 2500)
    # filter_stocks_rise('2024-08-09')
    # # generate_hx_day_stock_list(date='2024-07-15')
    # # filter_stocks(s=[{'code':'000550.SZ'}],date='2024-01-11',freq_l1='60min',freq_l2='15min',freq_l3='5min',freq_l4='1min',type_l1='buy3',pre_trade_date='2024-01-10',next_trade_date='2024-01-12',filter_mode='daily')
    tsds = TSDataSource()
    dateArr = reversed(tsds.getTradeDate('20240801', '20240810').tolist())
    # dateArr = ['20240730']
    for date in dateArr:
        send_qq_mail('Filter new zs','date:'+date+'start')
        # print('processing date:',date)
        try:
            pre_trade_date = tsds.getPreTradeDate(date)
            next_trade_date = tsds.getNextTradeDate(date)
            filter_new_zs_date(date,tsds.formatDateDB(pre_trade_date),tsds.formatDateDB(next_trade_date),'daily')
            send_qq_mail('Filter new zs', 'date:' + date + 'end')
        except Exception as e:
            print(e)

