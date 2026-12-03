import os.path
import time

import tushare as ts
from ts_data_source import TSDataSource
# from db.basic.DayRecordModel import get_day_record_freq_subtype
from db.basic.FilterKindStockModel import get_filter_lind_list
from ts_hx_finder_c4 import buy_sell as w_buy_sell
from ts_hx_finder_c1 import buy_sell
from ts_hx_finder_c4 import seg_force
import random
import numpy as np
from multiprocessing import Pool
from db.basic.ZBSPointDayRecordModel import add_zbs_point_stock
from db.basic.ZBSPointDayRecordModel import delete_stock_zbs_point
from db.basic.ZBSPointDayRecordModel import get_stock_zbs_point_day_list

from db.basic.ZBSPointL2DayRecordModel import add_zbs_point_l2_stock
from db.basic.ZBSPointL2DayRecordModel import delete_stock_zbs_l2_point
from db.basic.ZBSPointL2DayRecordModel import get_stock_zbs_point_l2_day_list
from db.basic.ZBSPointL3DayRecordModel import add_zbs_point_l3_stock
from db.basic.ZBSPointL3DayRecordModel import delete_stock_zbs_l3_point
from db.basic.ZBSPointL3DayRecordModel import get_stock_zbs_point_l3_day_list

from db.basic.ZBSPointL3PriceDayRecordModel import add_zbs_point_l3_price_stock
from db.basic.ZBSPointL3PriceDayRecordModel import delete_stock_zbs_l3_price
from db.basic.ZBSPointL3PriceDayRecordModel import get_stock_zbs_point_l3_price_day_list

from py_ts_macd_area3 import cal_stock_ld
import pandas as pd



def calculate_macd_near_zero_with_dates(stock_code,date):


    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    # start_date = tsds.getStartByEdate2(ts_date,250)
    start_date = '20220101'
    print('start_date:',start_date,'end_date:',ts_date)
    df = tsds.getStockInfoFreq(code=stock_code,startDate=start_date,endDate=ts_date,freq='D')
    # df = pro.daily(ts_code=stock_code, start_date=start_date, end_date=end_date)
    # df.sort_values(by="trade_date", inplace=True)
    print(df)

    short_window = 12
    long_window = 26
    signal_window = 9

    df['ema_short'] = df['close'].ewm(span=short_window, adjust=False).mean()
    df['ema_long'] = df['close'].ewm(span=long_window, adjust=False).mean()

    df['dif'] = df['ema_short'] - df['ema_long']
    df['dea'] = df['dif'].ewm(span=signal_window, adjust=False).mean()
    df['macd'] = 2 * (df['dif'] - df['dea'])

    print(df)
    macd_std = df['macd'].std()  # 计算MACD的标准差
    tolerance_ratio = get_dynamic_tolerance_ratio(df)
    print('tolerance_ratio:',tolerance_ratio)
    tolerance = round(macd_std * tolerance_ratio,2)  # 使用MACD标准差的10%作为tolerance
    print('tolerance:',tolerance)
    near_zero_df = df[df['macd'].abs() <= tolerance]
    near_zero_days = len(near_zero_df)
    near_zero_dates = near_zero_df['trade_date'].tolist()

    return near_zero_days, near_zero_dates


def get_dynamic_tolerance_ratio(df):
    return 0.20
    # volatility = df['close'].pct_change().std()
    #
    # if volatility < 0.01:  # 1% daily change
    #     return 0.05  # 5% tolerance ratio for low volatility stocks
    # elif volatility < 0.03:  # 3% daily change
    #     return 0.10  # 10% tolerance ratio for medium volatility stocks
    # else:
    #     return 0.20  # 20% tolerance ratio for high volatility stocks



def cal_t1(date,type_l1,type_l2,freq_l1,freq_l2):
    total_arr = []
    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    pre_trade_date = tsds.getPreTradeDate(ts_date)
    print('ts_date:',ts_date,'pre_date:',pre_trade_date)
    sl = get_filter_lind_list(date=date,type=type_l1,freq=freq_l1,kind='not_grow')
    for s in sl:
        stock_code = s.code
        # if stock_code != '605588.SH':
        #     continue
        if stock_code not in total_arr:
            total_arr.append(stock_code)
    print('total_arr:',total_arr)
    random.shuffle(total_arr)
    t_count = 30
    filterRangeCount = len(total_arr)
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    if t_count == 0:
        t_count = 1
    split_list = np.array_split(total_arr, t_count)
    p = Pool(t_count)
    print('split_list:', split_list)
    process_list = []
    for s in split_list:
        p.apply_async(cal_t2, args=(s, date, freq_l1, freq_l2, type_l1,type_l2,pre_trade_date))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')
    # print(total_arr)

def cal_t2(filter_code_arr,date,freq_l1,freq_l2,type_l1,type_l2,pre_trade_date):
    try:
        for stock_code in filter_code_arr:
            # if stock_code != '002519.SZ':
            #     continue
            days, dates = calculate_macd_near_zero_with_dates(stock_code, date)
            # print(dates)
            if dates[-1] != pre_trade_date:
                continue
            near_zero_days_count = cal_days_count(edate=date,near_dates=dates,pre_day_count=5)
            buy_list = w_cl_zs_fx(code=stock_code, date=date, freq=freq_l2)
            if len(buy_list) >= 0:
                print(
                    '########################################################################################################')
                con1 = False
                buyType = ''
                for bl in buy_list:
                    buyType = bl['subType']
                    if buyType == 'seg_buy':
                        continue
                    con1 = buyType == type_l2
                    if con1:
                        delete_stock_zbs_point(code=str(stock_code),l1_freq=str(freq_l1),l1_type=str(type_l1),l2_freq=str(freq_l2),l2_type=str(type_l2),date=str(date))
                        add_zbs_point_stock(code=str(stock_code), l1_freq=str(freq_l1), l1_type=str(type_l1),
                                               l2_freq=str(freq_l2), l2_type=str(type_l2), date=str(date),near_zero_days_count=str(near_zero_days_count))
                        # total_stocks.append(code)
                        # total_arr.append(stock_code)
    except Exception as e:
        print(e)

def cal_days_count(edate,near_dates,pre_day_count):
    tsds = TSDataSource()
    count = 0
    dates = tsds.getTradeDateCount(tsds.formatDateTS(edate),pre_day_count)
    print(dates)
    for d  in dates:
        if d in near_dates:
            count = count + 1
    print('count:',count)
    return count
def w_cl_zs_fx(code, date, freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    buy_list = w_buy_sell(code, date, df, freq)
    return buy_list

def w_cl_zs_fx_with_ccount(code, date, freq,count):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreqLastHeadCount(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq,headCount=count)
    buy_list = w_buy_sell(code, date, df, freq)
    return buy_list

def find_1min_buy23(date):
    total_arr = []
    s_list = get_stock_zbs_point_day_list(date=date)
    for s in s_list:
        code = s.code
        buy_list = w_cl_zs_fx(code=code,date=date,freq='1min')
        if len(buy_list) >= 0:
            print(
                '########################################################################################################')
            con1 = False
            buyType = ''
            for bl in buy_list:
                buyType = bl['subType']
                if buyType == 'seg_buy':
                    continue
                con1 = buyType == 'buy2' or buyType == 'buy3' or buyType == 'buy1'
                if con1:
                    delete_stock_zbs_l2_point(code=code,date=date,buy_type=buyType)
                    add_zbs_point_l2_stock(code=code,date=date,buy_type=buyType)
                    s_dict = {}
                    s_dict['code'] = code
                    s_dict['buy_type'] = buyType
                    total_arr.append(s_dict)
    print(total_arr)


def cal_stock_pz_bc(code,date,freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)

    cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq,seg=lines_arr[-1],data=df)
    cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq,seg=lines_arr[-3],data=df)

def cal_stock_pz_bc_leave_zs(code,date,freq,count,isreal,realdf):
    tsds = TSDataSource()
    if count > 0 and not isreal:
        df = tsds.getStockInfoFreqLastHeadCount(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                   endDate=tsds.formatDateTS(date), freq=freq,headCount=count)
    else:
        df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                   endDate=tsds.formatDateTS(date), freq=freq)
    if isreal:
        df = pd.concat([df, realdf], ignore_index=True)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    bc_txt = ''
    is_leave_zs = False
    if len(lines_arr) >=3 and len(pro_a_arr) > 1:
        line_3 = lines_arr[-3]
        line_1 = lines_arr[-1]
        zs_1 = eval(pro_a_arr[-1])
        if line_3['start_time'] == zs_1['end_time']:
            is_leave_zs = True
        if line_1['start_price'] < line_1['end_price'] and line_1['end_price'] >= line_3['end_price']:
            macd_area1,min_diff_value1,max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-1], data=df)
            macd_area3,min_diff_value3,max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-3], data=df)
            if macd_area1 < macd_area3 or max_diff_value1 < max_diff_value3:
                bc_txt = 'pz_up_bc'
        elif line_1['start_price'] > line_1['end_price'] and line_1['end_price'] <= line_3['end_price']:
            macd_area1, min_diff_value1, max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                        freq=freq, seg=lines_arr[-1], data=df)
            macd_area3, min_diff_value3, max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                        freq=freq, seg=lines_arr[-3], data=df)
            if macd_area1 > macd_area3 or min_diff_value1 > min_diff_value3:
                bc_txt = 'pz_down_bc'
    return is_leave_zs,bc_txt


def cal_stock_trend_bc(code,date,freq,count,isreal,realdf):
    tsds = TSDataSource()
    if count > 0 and not isreal:
        df = tsds.getStockInfoFreqLastHeadCount(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                   endDate=tsds.formatDateTS(date), freq=freq,headCount=count)
    else:
        df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                                   endDate=tsds.formatDateTS(date), freq=freq)
    if isreal:
        df = pd.concat([df, realdf], ignore_index=True)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    bc_txt = ''
    if len(lines_arr) >=3 and len(pro_a_arr) > 1:
        line_3 = lines_arr[-3]
        line_1 = lines_arr[-1]
        zs_1 = eval(pro_a_arr[-1])
        zs_2 = eval(pro_a_arr[-2])
        if zs_1['zg'] > zs_2['zg'] and zs_1['zd'] > zs_2['zd']:
            if line_1['start_time'] == zs_1['end_time'] and line_1['start_price'] < line_1['end_price'] and line_1['end_price'] > float(zs_1['zg']):
                trend_pre_line_index = -int(zs_1['size']) - 1
                trend_pre_line = lines_arr[trend_pre_line_index]
                print('trend_pre_line', trend_pre_line)
                if trend_pre_line['start_price'] > trend_pre_line['end_price']:
                    trend_pre_line = lines_arr[trend_pre_line_index - 1]
                    print('trend_pre_line2', trend_pre_line)

                macd_area1, min_diff_value1, max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=lines_arr[-1], data=df)
                macd_area3, min_diff_value3, max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=trend_pre_line, data=df)
                if macd_area1 < macd_area3 or max_diff_value1 < max_diff_value3:
                    bc_txt = 'trend_up_bc'
        elif zs_1['zg'] < zs_2['zg'] and  zs_1['zd'] < zs_2['zd']:
            if line_1['start_time'] == zs_1['end_time'] and line_1['start_price'] > line_1['end_price'] and line_1['end_price'] < float(zs_1['dd']):
                trend_pre_line_index = -int(zs_1['size']) - 1
                trend_pre_line = lines_arr[trend_pre_line_index]
                print('trend_pre_line', trend_pre_line)
                if trend_pre_line['start_price'] < trend_pre_line['end_price']:
                    trend_pre_line = lines_arr[trend_pre_line_index - 1]
                    print('trend_pre_line2', trend_pre_line)

                macd_area1, min_diff_value1, max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=lines_arr[-1], data=df)
                macd_area3, min_diff_value3, max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=trend_pre_line, data=df)
                if macd_area1 > macd_area3 or min_diff_value1 > min_diff_value3:
                    bc_txt = 'trend_down_bc'
    return bc_txt


def cal_stock_pz_bc_leave_zs_2(code,date,freq,df):
    tsds = TSDataSource()
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    bc_txt = ''
    is_leave_zs = False
    if len(lines_arr) >=3 and len(pro_a_arr) > 1:
        line_3 = lines_arr[-3]
        line_1 = lines_arr[-1]
        zs_1 = eval(pro_a_arr[-1])
        if line_3['start_time'] == zs_1['end_time']:
            is_leave_zs = True
        if line_1['start_price'] < line_1['end_price'] and line_1['end_price'] >= line_3['end_price']:
            macd_area1,min_diff_value1,max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-1], data=df)
            macd_area3,min_diff_value3,max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-3], data=df)
            if macd_area1 < macd_area3 or max_diff_value1 < max_diff_value3:
                bc_txt = 'pz_up_bc'
        elif line_1['start_price'] > line_1['end_price'] and line_1['end_price'] <= line_3['end_price']:
            macd_area1, min_diff_value1, max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                        freq=freq, seg=lines_arr[-1], data=df)
            macd_area3, min_diff_value3, max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                        freq=freq, seg=lines_arr[-3], data=df)
            if macd_area1 > macd_area3 or min_diff_value1 > min_diff_value3:
                bc_txt = 'pz_down_bc'
    return is_leave_zs,bc_txt


def cal_stock_trend_bc2(code,date,freq,df):
    tsds = TSDataSource()
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    bc_txt = ''
    if len(lines_arr) >=3 and len(pro_a_arr) > 1:
        line_3 = lines_arr[-3]
        line_1 = lines_arr[-1]
        zs_1 = eval(pro_a_arr[-1])
        zs_2 = eval(pro_a_arr[-2])
        if zs_1['zg'] > zs_2['zg'] and zs_1['zd'] > zs_2['zd']:
            if line_1['start_time'] == zs_1['end_time'] and line_1['start_price'] < line_1['end_price'] and line_1['end_price'] > float(zs_1['zg']):
                trend_pre_line_index = -int(zs_1['size']) - 1
                trend_pre_line = lines_arr[trend_pre_line_index]
                print('trend_pre_line', trend_pre_line)
                if trend_pre_line['start_price'] > trend_pre_line['end_price']:
                    trend_pre_line = lines_arr[trend_pre_line_index - 1]
                    print('trend_pre_line2', trend_pre_line)

                macd_area1, min_diff_value1, max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=lines_arr[-1], data=df)
                macd_area3, min_diff_value3, max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=trend_pre_line, data=df)
                if macd_area1 < macd_area3 or max_diff_value1 < max_diff_value3:
                    bc_txt = 'trend_up_bc'
        elif zs_1['zg'] < zs_2['zg'] and  zs_1['zd'] < zs_2['zd']:
            if line_1['start_time'] == zs_1['end_time'] and line_1['start_price'] > line_1['end_price'] and line_1['end_price'] < float(zs_1['dd']):
                trend_pre_line_index = -int(zs_1['size']) - 1
                trend_pre_line = lines_arr[trend_pre_line_index]
                print('trend_pre_line', trend_pre_line)
                if trend_pre_line['start_price'] < trend_pre_line['end_price']:
                    trend_pre_line = lines_arr[trend_pre_line_index - 1]
                    print('trend_pre_line2', trend_pre_line)

                macd_area1, min_diff_value1, max_diff_value1 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=lines_arr[-1], data=df)
                macd_area3, min_diff_value3, max_diff_value3 = cal_stock_ld(code=code, date=tsds.formatDateTS(date),
                                                                            freq=freq, seg=trend_pre_line, data=df)
                if macd_area1 > macd_area3 or min_diff_value1 > min_diff_value3:
                    bc_txt = 'trend_down_bc'
    return bc_txt





def cal_stock_pz_bc(code,date,freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq,seg=lines_arr[-1],data=df)
    cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq,seg=lines_arr[-3],data=df)

def cal_stock_pz_bc_jq(code,date,freq):
    tsds = TSDataSource()
    next_trade_date = tsds.getNextTradeDate(tsds.formatDateTS(date))
    df = tsds.getStockInfoFreqLastHeadCount(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                               endDate=next_trade_date, freq=freq,headCount=5)
    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
    cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq,seg=lines_arr[-1],data=df)
    cal_stock_ld(code=code,date=tsds.formatDateTS(date),freq=freq,seg=lines_arr[-3],data=df)


def filter_freq_buy_stocks(date,next_date,freq):
    total_arr = []
    zstockscl = get_stock_zbs_point_day_list(date=date)
    tsds = TSDataSource()
    for zs in zstockscl:
        code = zs.code
        if code not in total_arr:
            total_arr.append(code)
    print('total_arr:', total_arr)
    random.shuffle(total_arr)
    t_count = 30
    filterRangeCount = len(total_arr)
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    if t_count == 0:
        t_count = 1
    split_list = np.array_split(total_arr, t_count)
    p = Pool(t_count)
    print('split_list:', split_list)
    process_list = []
    for s in split_list:
        p.apply_async(filter_freq_buy_stocks_p, args=(date,tsds.formatDateTS(next_date),freq,s))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')
    # print(total_arr)


def filter_freq_buy_stocks_p(date,next_date,freq,codeArr):
    try:
        stocks = []
        price_support_dict = {}
        price_target_dict = {}
        price_zs_finished_dict = {}
        l3_price_cl = get_stock_zbs_point_l3_price_day_list(date=date)
        for l3c in l3_price_cl:
            price_support_dict[l3c.code] = l3c.support_price
            price_target_dict[l3c.code] = l3c.target_price
            price_zs_finished_dict[l3c.code] = l3c.is_zs_finished

        # zstockscl = get_stock_zbs_point_day_list(date=date)
        tsds = TSDataSource()
        # next_trade_date = tsds.getNextTradeDate(tsds.formatDateTS(date))
        next_trade_date = next_date
        for zs in codeArr:
            code = zs
            file_name = code+date+freq+'.csv'
            print('file_name:',file_name)
            full_file_name = 'E:\\sd\\'+file_name
            if not os.path.exists((full_file_name)):

                df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                                                    endDate=next_trade_date, freq=freq)
                df.to_csv(full_file_name)
                last_date = df['trade_date'].values[-1]
                last_date_df = df[df['trade_date'] == last_date]
                df = df.drop(last_date_df.index)
                df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
                last_line = lines_arr[-1]
                pre_line = lines_arr[-2]
                last_zs = eval(pro_a_arr[-1])
                if pre_line['end_time'] == last_zs['end_time']:
                    is_zs_finished = '0'
                else:
                    is_zs_finished = '1'

                support_price = min(last_line['start_price'],last_line['end_price'])
                target_price = max(last_line['start_price'],last_line['end_price'])
                delete_stock_zbs_l3_price(code=str(code),date=str(date))
                add_zbs_point_l3_price_stock(code=str(code),date=str(date),support_price=str(support_price),target_price=str(target_price),is_zs_finished=str(is_zs_finished))

                price_support_dict[code] = str(support_price)
                price_target_dict[code] = str(target_price)
                price_zs_finished_dict[code] = str(is_zs_finished)

            for i in range(2,59):
                df = pd.read_csv(full_file_name)
                last_date = df['trade_date'].values[-1]
                last_date_df = df[df['trade_date'] == last_date]
                df = df.drop(last_date_df.index)
                last_date_df = last_date_df.head(i)
                # df = df.concat(last_date_df)
                df = pd.concat([df, last_date_df])
                last_close_price = df['close'].values[-1]
                print('last_close:',last_close_price)
                print('price_target:',price_target_dict[code])
                if last_close_price < float(price_target_dict[code]):
                    continue
                df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
                o_df = df.copy()
                o_df.drop(o_df.tail(2).index, inplace=True)
                print(o_df)
                o_df1, o_lines_arr, o_pro_a_arr, o_tailsDict = buy_sell(code, date, o_df, freq)
                o_last_line = o_lines_arr[-1]
                o_pre_line = o_lines_arr[-2]
                last_line = lines_arr[-1]
                last_zs = eval(pro_a_arr[-1])
                pre_line = lines_arr[-2]
                print('pre_line:',pre_line)
                print('last_zs:',last_zs)
                con1 = last_line['start_price'] < last_line['end_price']
                con2 = pre_line['end_time'] == last_zs['end_time']
                if not con2:
                    break
                con3 = last_line['end_price'] > pre_line['start_price']
                con4 = o_last_line['end_price'] <= o_pre_line['start_price']
                con5 = df['close'].values[-1] >= float(last_zs['zg'])*0.98
                if  con1 and con2  and con3 and con4 and con5:
                    macd_area,min_diff,max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-1], data=df)
                    macd_area2,min_diff2,max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-3], data=df)
                    if macd_area > macd_area2:
                        stocks.append(code)
                        trade_bc_percent = macd_area / macd_area2
                        delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='buy1_new_up', freq=freq)
                        add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='buy1_new_up',
                                               freq=str(freq),
                                               trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                               pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                               trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                               trade_bc_percent=str(trade_bc_percent),
                                               support_price=str(float(last_zs['zg']))
                                               )
                        break
                    else:
                        break
        print('|||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||',stocks)
    except Exception as e:
        print(e)

def cal_stock_trade_state(date):
   tsds = TSDataSource()
   l3cl =  get_stock_zbs_point_l3_day_list(date=date)
   dateArr = tsds.getTradeDate(startDate=tsds.formatDateTS(date),endDate='20231018')[::-1]
   print(dateArr)
   index = 1
   for l3c in l3cl:
       code = l3c.code
       # if code != '600228.SH':
       #     continue
       freq = l3c.freq
       date = l3c.date
       if 'sell' in l3c.buy_type:
           index = index + 1
           continue
       for d in dateArr:
           next_trade_date = d
           next_date = tsds.formatDateDB(next_trade_date)
           file_name = code + next_date + freq + '.csv'
           print('file_name:', file_name)
           full_file_name = 'E:\\sd_sell\\' + file_name
           if not os.path.exists((full_file_name)):
               df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                                          endDate=next_trade_date, freq=freq)
               df.to_csv(full_file_name)

           df = pd.read_csv(full_file_name)

           last_date = df['trade_date'].values[-1]
           last_date_df = df[df['trade_date'] == last_date]
           df = df.drop(last_date_df.index)
           last_date_df = last_date_df.head(2)
           # df = df.concat(last_date_df)
           df = pd.concat([df, last_date_df])
           if df['trade_time'].values[-1] < l3c.buy_time:
               continue
           last_close_price = df['close'].values[-1]
           print('last_close:', last_close_price)
           df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
           o_df = df.copy()
           o_df.drop(o_df.tail(2).index, inplace=True)
           print(o_df)
           o_df1, o_lines_arr, o_pro_a_arr, o_tailsDict = buy_sell(code, date, o_df, freq)
           o_last_line = o_lines_arr[-1]
           o_pre_line = o_lines_arr[-2]
           last_line = lines_arr[-1]
           last_zs = eval(pro_a_arr[-1])
           pre_line = lines_arr[-2]
           print('pre_line:', pre_line)
           print('last_zs:', last_zs)
           con2 = pre_line['end_time'] == last_zs['end_time']
           if last_close_price < float(l3c.support_price):
               delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='sell_low_support', freq=freq)
               add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='sell_low_support',
                                      freq=str(freq),
                                      trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                      pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                      trade_line_area1=str('0'), trade_line_area2=str('0'),
                                      trade_bc_percent=str('0'),
                                      support_price=str(float(last_zs['zg']) * 0.98))
               break
           if con2:
               is_last_line_up = last_line['start_price'] < last_line['end_price']
               ## 判断是否向上盘背
               if is_last_line_up:
                   ##判断当前线段是否超越上个线段高点
                   if last_line['end_price'] >= pre_line['start_price']:
                       print('判断是否盘整背驰::向上')
                       macd_area, min_diff, max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(next_date), freq=freq,
                                                                    seg=lines_arr[-1], data=df)
                       macd_area2, min_diff2, max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(next_date),
                                                                       freq=freq,
                                                                       seg=lines_arr[-3], data=df)
                       if macd_area < macd_area2:
                           trade_bc_percent = macd_area/macd_area2
                           delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='sell_pz_bc_up', freq=freq)
                           add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='sell_pz_bc_up',
                                                  freq=str(freq),
                                                  trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                                  pre_line=str(pre_line),trade_price=str(df['close'].values[-1]),trade_line_area1=str(macd_area),trade_line_area2=str(macd_area2),
                                                  trade_bc_percent=str(trade_bc_percent),
                                                  support_price=str(float(last_zs['zg'])*0.98)
                                                  )
                           print('code:', code,'date:',date, 'state:', 'sell')
                           break
               else:
                   if last_line['end_price'] <= pre_line['end_price']:
                       print('判断是否盘整背驰::向下')
                       macd_area, min_diff, max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(next_date), freq=freq,
                                                                    seg=lines_arr[-1], data=df)
                       macd_area2, min_diff2, max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(next_date),
                                                                       freq=freq,
                                                                       seg=lines_arr[-3], data=df)
                       if macd_area < macd_area2:
                           trade_bc_percent = macd_area / macd_area2
                           delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='sell_pz_bc_up',
                                                     freq=freq)
                           add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='sell_pz_bc_up',
                                                  freq=str(freq),
                                                  trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                                  pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                                  trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                                  trade_bc_percent=str(trade_bc_percent),
                                                  support_price=str(float(last_zs['zg']) * 0.98)
                                                  )
                           print('code:', code,'date:',date, 'state:', 'sell')
                           break


if __name__ == "__main__":

    # filter_freq_buy_stocks_p(date='2023-09-28',freq='1min',codeArr=['600186.SH'])
    # tsds = TSDataSource()
    # dateArr = tsds.getTradeDate('20230918','20230922')
    # for d in dateArr:
    #     cal_stock_trade_state(tsds.formatDateDB(d))
    # w_cl_zs_fx(code='603527.SH',date='2023-09-19',freq='1min')

    # for d in dateArr:
    #     for i in range(1,59):
    #         filter_freq_buy_stocks(date=tsds.formatDateDB(d),next_date=tsds.formatDateDB(tsds.getNextTradeDate(d)), freq='5min',headCount=i)

    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20230901','20231012')
    for date in dateArr:
        print('processing:',date)
        next_date  = tsds.formatDateDB(tsds.getNextTradeDate(date))
        filter_freq_buy_stocks(date=tsds.formatDateDB(date),freq='5min',next_date=next_date)
        # filter_freq_buy_stocks(date=tsds.formatDateDB(date),freq='5min',headCount=2,next_date=next_date)

    # cal_stock_pz_bc_jq(code='603277.SH',date='2023-10-09',freq='1min')
    # days,dates = calculate_macd_near_zero_with_dates('002292.SZ','2023-07-13')
    # print('dates:',dates)
    # cal_days_count('2023-09-11',dates,5)
    # w_cl_zs_fx(code='603377.SH',date='2023-05-10',freq='1min')
    # w_cl_zs_fx_with_ccount(code='000021.SZ',date='2023-07-19',freq='1min',count=40)
    # w_cl_zs_fx(code='301030.SZ',date='2023-03-14',freq='1min')
    # tsds = TSDataSource()
    # dateArr = tsds.getTradeDate('20230101','20230831')
    # for date in dateArr:
    #     cal_t1(date=tsds.formatDateDB(date), type_l1='buy3', type_l2='buy1', freq_l1='60min', freq_l2='30min')
    #     cal_t1(date=tsds.formatDateDB(date),type_l1='buy3',type_l2='buy1',freq_l1='60min',freq_l2='5min')
    # find_1min_buy23('2023-09-13')
