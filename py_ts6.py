import os.path
import time

import tushare as ts
from ts_data_source import TSDataSource
# from db.basic.DayRecordModel import get_day_record_freq_subtype
from db.basic.FilterKindStockModel import get_filter_lind_list
from ts_hx_finder_c5 import buy_sell as w_buy_sell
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
from ESHangYe import ESHangYe

from ts_hx_finder_c5 import buy_sell as w_buy_sell

from db.basic.SignalStockUniverseModel2 import create_stock_universe_item as add_signal_stock
from db.basic.SignalStockUniverseModel2 import remove_universe_stock2 as remove_signal_stock

from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list_type_zs
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list_type_zs_line
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list_type_line

import talib as ta

from py_ts5 import cal_stock_pz_bc_leave_zs
from py_ts5 import cal_stock_trend_bc




def calculate_is_near_first_macd_up_cycle(code,startDate,endDate):
    is_all_macd_below_zero = True
    tsds = TSDataSource()
    start_date = '20210104'
    df = tsds.getStockInfoFreq(code=code,startDate=start_date,endDate=endDate,freq='D')
    # print(df)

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
    print('tolerance_ratio:', tolerance_ratio)
    tolerance = round(macd_std * tolerance_ratio, 2)  # 使用MACD标准差的10%作为tolerance
    print('tolerance:', tolerance)
    near_zero_df = df[df['macd'].abs() <= tolerance]
    near_zero_days = len(near_zero_df)
    near_zero_dates = near_zero_df['trade_date'].tolist()
    # 寻找第一个死叉点
    start_index = df[df['trade_date'] == startDate].index.values[0]
    print('start_index:',start_index)
    df = df.drop(df.head(start_index).index)
    print(df)
    dead_cross_index = None
    for i in range(len(df)-1):
        if df['macd'].values[i] > 0 and df['macd'].values[i+1] < 0:
            dead_cross_index = i
            break

    # 如果没有死叉点，则返回False
    if dead_cross_index is None:
        is_all_macd_below_zero = False
    print('死叉的位置:',df['trade_date'].values[dead_cross_index])

    if dead_cross_index is not None:
        tick_macd_up_count = 0
        for i in range(dead_cross_index+1,len(df)):
            macd = df['macd'].values[i]
            if macd > 0 and macd > tolerance:
                # is_all_macd_below_zero = False
                tick_macd_up_count = tick_macd_up_count+1
                if tick_macd_up_count > 3:
                    is_all_macd_below_zero = False
                    break
    print('is_all_macd_below_zero:',is_all_macd_below_zero)
    is_macd_near_zero_con1 = df['macd'].values[-1] > df['macd'].values[-2]
    is_macd_near_zero_con2 = near_zero_dates[-1] == df['trade_date'].values[-1]
    is_macd_near_zero = is_macd_near_zero_con1 and is_macd_near_zero_con2
    return is_all_macd_below_zero,is_macd_near_zero


def calculate_macd_with_current_price(stock_code,date,current_price):
    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    # start_date = tsds.getStartByEdate2(ts_date,250)
    start_date = '20210104'
    print('start_date:', start_date, 'end_date:', ts_date)
    df = tsds.getStockInfoFreq(code=stock_code, startDate=start_date, endDate=ts_date, freq='D')
    close_price_arr = df['close'].values
    close_price_arr = np.append(close_price_arr,current_price)
    macd, macdsignal, macdhist = ta.MACD(close_price_arr, fastperiod=12, slowperiod=26, signalperiod=9)
    last_macd = round(macdhist[-1],4)*2
    pre_macd = round(macdhist[-2],4) *2
    print('last_macd:',last_macd,'pre_macd:',pre_macd)
    return last_macd > pre_macd

def calculate_macd_near_zero_with_dates(stock_code,date):


    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    # start_date = tsds.getStartByEdate2(ts_date,250)
    start_date = '20210104'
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
    print(near_zero_dates)

    return near_zero_days, near_zero_dates

def calculate_is_macd_near_zero(stock_code,date,freq):
    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    # start_date = tsds.getStartByEdate2(ts_date,250)
    start_date = '20210104'
    print('start_date:',start_date,'end_date:',ts_date)
    df = tsds.getStockInfoFreq(code=stock_code,startDate=start_date,endDate=ts_date,freq=freq)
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
    is_macd_near_zero_con1 = df['macd'].values[-1] > df['macd'].values[-2] * 1.01
    is_macd_near_zero_con2 = abs(df['macd'].values[-1]) <= tolerance
    is_macd_near_zero = is_macd_near_zero_con1 and is_macd_near_zero_con2
    last_dif = df['dif'].values[-1]
    last_dea = df['dea'].values[-1]
    macd_type = ''
    if last_dif > 0 and last_dea > 0:
        if last_dif > tolerance and last_dea > tolerance:
            macd_type = 'dif_dea_above_zero'
        else:
            macd_type = 'dif_dea_above_near_zero'
    else:
        if last_dif < 0 and last_dea < 0:
            if abs(last_dif) < tolerance and abs(last_dea) < tolerance:
                macd_type = 'dif_dea_below_near_zero'
    return is_macd_near_zero,macd_type

def calculate_macd_near_zero_with_dates2(stock_code,date,freq,df_temp):
    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    # start_date = tsds.getStartByEdate2(ts_date,250)
    start_date = '20210104'
    print('start_date:',start_date,'end_date:',ts_date)
    df_1 = tsds.getStockInfoFreq(code=stock_code,startDate=start_date,endDate=ts_date,freq=freq)
    df = pd.concat([df_1, df_temp], ignore_index=True)

    # df = pro.daily(ts_code=stock_code, start_date=start_date, end_date=end_date)
    # df.sort_values(by="trade_date", inplace=True)
    # print(df)
    # df = df_o.copy()
    # index_to_drop = df[df['trade_date'] == start_date]
    # print('-------------------------------------------------index to drop:',len(index_to_drop))
    # if len(index_to_drop) > 0:
    #     d_index = index_to_drop.index[0]
    #     df.drop(index=df.index[:d_index], inplace=True)
    #     df = df.reset_index(drop=True)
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
    if freq == 'D':
        near_zero_dates = near_zero_df['trade_date'].tolist()
    else:
        near_zero_dates = near_zero_df['trade_time'].tolist()
    # last_macd,count = get_continuous_macd_periods(df)
    # print('count:',count,'last_macd:',last_macd)
    count = 0

    is_macd_near_zero_con1 = df['macd'].values[-1] > df['macd'].values[-2]
    is_macd_near_zero_con2 = near_zero_dates[-1] == df['trade_date'].values[-1]
    is_macd_near_zero = is_macd_near_zero_con1 and is_macd_near_zero_con2
    # return near_zero_days, near_zero_dates,count,df
    return is_macd_near_zero

def calculate_dif_dea_near_zero_with_dates(stock_code, date):
    tsds = TSDataSource()
    ts_date = date #tsds.formatDateTS(date)
    start_date = '20210101'
    print('start_date:', start_date, 'end_date:', ts_date)

    df = tsds.getStockInfoFreq(code=stock_code, startDate=start_date, endDate=ts_date, freq='D')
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

    dif_std = df['dif'].std()  # 计算DIF的标准差
    dea_std = df['dea'].std()  # 计算DEA的标准差
    macd_std = df['macd'].std()

    tolerance_ratio = get_dynamic_tolerance_ratio(df)
    print('tolerance_ratio:', tolerance_ratio)

    dif_tolerance = round(dif_std * tolerance_ratio, 2)  # 使用DIF标准差的10%作为tolerance
    dea_tolerance = round(dea_std * tolerance_ratio, 2)  # 使用DEA标准差的10%作为tolerance
    macd_tolerance = round(macd_std * tolerance_ratio, 2)  # 使用DEA标准差的10%作为tolerance
    print('dif_tolerance:', dif_tolerance)
    print('dea_tolerance:', dea_tolerance)
    print('macd_tolerance:', macd_tolerance)


    near_zero_df = df[(df['dif'].abs() <= dif_tolerance) & (df['dea'].abs() <= dea_tolerance) & (df['macd'].abs() <= macd_tolerance)]
    print(near_zero_df)
    near_zero_days = len(near_zero_df)
    near_zero_dates = near_zero_df['trade_date'].tolist()

    near_zero_df2 = df[df['macd'].abs() <= macd_tolerance]
    near_zero_days2 = len(near_zero_df2)
    near_zero_dates2 = near_zero_df2['trade_date'].tolist()

    is_macd_gold_cross = df['macd'].values[-1] >=0 and df['macd'].values[-2] < 0


    return near_zero_days, near_zero_dates,near_zero_days2,near_zero_dates2,is_macd_gold_cross



def calculate_dif_dea_near_zero_with_dates2(stock_code,line_start_date,date):
    tsds = TSDataSource()
    ts_date = date #tsds.formatDateTS(date)
    start_date = '20250101'
    print('start_date:', start_date, 'end_date:', ts_date)

    df = tsds.getStockInfoFreq(code=stock_code, startDate=start_date, endDate=ts_date, freq='30min')
    print(df)

    short_window = 12
    long_window = 26
    signal_window = 9

    df['ema_short'] = df['close'].ewm(span=short_window, adjust=False).mean()
    df['ema_long'] = df['close'].ewm(span=long_window, adjust=False).mean()

    df['dif'] = df['ema_short'] - df['ema_long']
    df['dea'] = df['dif'].ewm(span=signal_window, adjust=False).mean()
    df['macd'] = 2 * (df['dif'] - df['dea'])
    line_start_date_ts = tsds.formatDate4(line_start_date)
    first_corss_zero_index_arr = []
    first_cross_zero_index_time_arr = []
    for idx, row in df.iterrows():
        bar_start_date_ts = tsds.formatDate4(df['trade_time'].values[idx])
        if(bar_start_date_ts > line_start_date_ts):
            if df['dif'].values[idx] > 0 and df['dif'].values[idx-1] < 0 :
                if df['dea'].values[idx] > df['dea'].values[idx - 1]:
                    first_corss_zero_index_arr.append(idx)
                    first_cross_zero_index_time_arr.append(df['trade_time'].values[idx])
                    print('bar info:','open:',df['open'].values[idx],'close:',df['close'].values[idx])

    print('dif上穿0轴的索引：',first_corss_zero_index_arr)
    print('dif上穿0轴的时间：', first_cross_zero_index_time_arr)

    return first_corss_zero_index_arr,first_cross_zero_index_time_arr



def calculate_dif_crosses(stock_code, line_start_date, date):
    tsds = TSDataSource()
    # 格式化查询区间
    ts_date = date
    start_date = '20190101'
    print('fetch from', start_date, 'to', ts_date)

    # 拉取 30 分钟线
    df = tsds.getStockInfoFreq(
        code=stock_code,
        startDate=start_date,
        endDate=ts_date,
        freq='30min'
    )
    if df.empty:
        return [], []

    # 确保 trade_time 是 datetime，并排序
    df['trade_time'] = pd.to_datetime(df['trade_time'])
    df = df.sort_values('trade_time').reset_index(drop=True)

    # 计算 MACD 指标
    df['ema_short'] = df['close'].ewm(span=12, adjust=False).mean()
    df['ema_long']  = df['close'].ewm(span=26, adjust=False).mean()
    df['dif']       = df['ema_short'] - df['ema_long']
    df['dea']       = df['dif'].ewm(span=9, adjust=False).mean()
    df['macd']      = 2 * (df['dif'] - df['dea'])

    # 将 line_start_date 转为同样的 datetime
    line_start_dt = pd.to_datetime(line_start_date)

    # 用向量化方式判断：上一周期 < 0 且 本周期 > 0，且在 line_start_date 之后
    mask_after = df['trade_time'] > line_start_dt
    mask_cross = (df['dif'].shift(1) < 0) & (df['dif'] > 0)

    crossings = df.loc[mask_after & mask_cross, ['trade_time']]

    # 索引列表和对应的时间列表
    index_list = crossings.index.tolist()
    time_list  = crossings['trade_time'].tolist()

    print('dif 上穿 0 轴的索引：', index_list)
    print('dif 上穿 0 轴的时间：', time_list)

    return index_list, time_list



def calculate_strict_dif_crosses(stock_code, line_start_date, date):
    tsds = TSDataSource()
    # 格式化查询区间
    ts_date = date
    start_date = '20190101'
    print('fetch from', start_date, 'to', ts_date)

    # 拉取 30 分钟线
    df = tsds.getStockInfoFreq(
        code=stock_code,
        startDate=start_date,
        endDate=ts_date,
        freq='30min'
    )
    if df.empty:
        return [], []

    # 确保 trade_time 是 datetime，并按时间排序、重置索引
    df['trade_time'] = pd.to_datetime(df['trade_time'])
    df = df.sort_values('trade_time').reset_index(drop=True)

    # 计算 MACD 的 DIF
    df['ema_short'] = df['close'].ewm(span=12, adjust=False).mean()
    df['ema_long']  = df['close'].ewm(span=26, adjust=False).mean()
    df['dif']       = df['ema_short'] - df['ema_long']

    # 将 line_start_date 转为 datetime
    line_start_dt = pd.to_datetime(line_start_date)

    # 条件掩码：
    # 1) 时间在开始线之后
    mask_after = df['trade_time'] > line_start_dt

    # 2) 前两根 DIF < 0
    mask_prev2_below = (df['dif'].shift(2) < 0) & (df['dif'].shift(1) < 0)

    # 3) 当前 DIF > 0 且下一根 DIF > 0
    mask_next2_above = (df['dif'] > 0) & (df['dif'].shift(-1) > 0)

    # 合并：只有同时满足以上三条，才算一次有效上穿
    mask_strict_cross = mask_after & mask_prev2_below & mask_next2_above

    crossings = df.loc[mask_strict_cross, ['trade_time']]

    index_list = crossings.index.tolist()
    time_list  = crossings['trade_time'].tolist()

    print('严格 DIF 上穿 0 轴的索引：', index_list)
    print('严格 DIF 上穿 0 轴的时间：', time_list)

    return index_list, time_list


def get_continuous_macd_periods(df):
    macd_hist = df['macd']
    latest_macd = macd_hist.iloc[-1]
    count = 0

    if latest_macd > 0:
        for value in reversed(macd_hist):
            if value > 0:
                count += 1
            else:
                break
    else:
        for value in reversed(macd_hist):
            if value < 0:
                count += 1
            else:
                break

    return latest_macd, count

def calculate_dif_dea_near_zero_with_dates_freq(stock_code, date,freq):
    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    start_date = '20210101'
    print('start_date:', start_date, 'end_date:', ts_date)

    df = tsds.getStockInfoFreq(code=stock_code, startDate=start_date, endDate=ts_date, freq=freq)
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

    dif_std = df['dif'].std()  # 计算DIF的标准差
    dea_std = df['dea'].std()  # 计算DEA的标准差
    macd_std = df['macd'].std()

    tolerance_ratio = get_dynamic_tolerance_ratio(df)
    print('tolerance_ratio:', tolerance_ratio)

    dif_tolerance = round(dif_std * tolerance_ratio, 2)  # 使用DIF标准差的10%作为tolerance
    dea_tolerance = round(dea_std * tolerance_ratio, 2)  # 使用DEA标准差的10%作为tolerance
    macd_tolerance = round(macd_std * tolerance_ratio, 2)  # 使用DEA标准差的10%作为tolerance
    print('dif_tolerance:', dif_tolerance)
    print('dea_tolerance:', dea_tolerance)
    print('macd_tolerance:', macd_tolerance)


    near_zero_df = df[(df['dif'].abs() <= dif_tolerance) & (df['dea'].abs() <= dea_tolerance) & (df['macd'].abs() <= macd_tolerance)]
    print(near_zero_df)
    near_zero_days = len(near_zero_df)
    if freq == 'D':
        near_zero_dates = near_zero_df['trade_date'].tolist()
    else:
        near_zero_dates = near_zero_df['trade_time'].tolist()

    near_zero_df2 = df[df['macd'].abs() <= macd_tolerance]
    near_zero_days2 = len(near_zero_df2)
    if freq == 'D':
        near_zero_dates2 = near_zero_df2['trade_date'].tolist()
    else:
        near_zero_dates2 = near_zero_df2['trade_time'].tolist()

    is_macd_gold_cross = df['macd'].values[-1] >=0 and df['macd'].values[-2] < 0

    return near_zero_days, near_zero_dates,near_zero_days2,near_zero_dates2,is_macd_gold_cross


def calculate_macd(stock_code,date):


    tsds = TSDataSource()
    ts_date = tsds.formatDateTS(date)
    # start_date = tsds.getStartByEdate2(ts_date,250)
    start_date = '20230701'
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

    return df['dif'].values
def get_dynamic_tolerance_ratio(df):
    return 0.3
    # volatility = df['close'].pct_change().std()
    #
    # if volatility < 0.01:  # 1% daily change
    #     return 0.15  # 5% tolerance ratio for low volatility stocks
    # elif volatility < 0.03:  # 3% daily change
    #     return 0.25  # 10% tolerance ratio for medium volatility stocks
    # else:
    #     return 0.3  # 20% tolerance ratio for high volatility stocks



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
        # eshy = ESHangYe()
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

            # if code != '600239.SH':
            #     continue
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

                if last_line['start_price'] < last_line['end_price'] < pre_line['start_price']:
                    support_price = min(pre_line['start_price'], pre_line['end_price'])
                    target_price = max(pre_line['start_price'], pre_line['end_price'])
                else:
                    support_price = min(last_line['start_price'],last_line['end_price'])
                    target_price = max(last_line['start_price'],last_line['end_price'])
                delete_stock_zbs_l3_price(code=str(code),date=str(date))
                add_zbs_point_l3_price_stock(code=str(code),date=str(date),support_price=str(support_price),target_price=str(target_price),is_zs_finished=str(is_zs_finished))

                price_support_dict[code] = str(support_price)
                price_target_dict[code] = str(target_price)
                price_zs_finished_dict[code] = str(is_zs_finished)

            # last_date_df = eshy.get_code_k_line(stockcode=code, freq=freq)
            for i in range(1,239):
                df = pd.read_csv(full_file_name)
                last_date = df['trade_date'].values[-1]
                last_date_df = df[df['trade_date'] == last_date]
                df = df.drop(last_date_df.index)
                last_date_df_piece = last_date_df.head(i)
                # df = df.concat(last_date_df_piece)
                df = pd.concat([df, last_date_df_piece],ignore_index=True)
                last_close_price = df['close'].values[-1]
                p_last_close_price = df['close'].values[-2]
                print('last_close:',last_close_price)
                print('price_target:',price_target_dict[code])
                if last_close_price >= float(price_target_dict[code]) > p_last_close_price:
                    dif = calculate_macd(stock_code=code, date=date)
                    if dif[-1] < dif[-2]:
                        continue
                    # delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='buy1_new_up', freq=freq)
                    # add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='buy1_new_up',
                    #                        freq=str(freq),
                    #                        trade_time=df['trade_time'].values[-1], last_line=str(''),
                    #                        pre_line=str(''), trade_price=str(df['close'].values[-1]),
                    #                        trade_line_area1=str('0'), trade_line_area2=str('0'),
                    #                        trade_bc_percent=str('1'),
                    #                        support_price=str(price_support_dict[code])
                    #                        )
                    # break
                    df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, date, df, freq)
                    # o_df = df.copy()
                    # o_df.drop(o_df.tail(2).index, inplace=True)
                    # print(o_df)
                    # o_df1, o_lines_arr, o_pro_a_arr, o_tailsDict = buy_sell(code, date, o_df, freq)
                    # o_last_line = o_lines_arr[-1]
                    # o_pre_line = o_lines_arr[-2]
                    last_line = lines_arr[-1]
                    last_zs = eval(pro_a_arr[-1])
                    pre_line = lines_arr[-2]
                    print('pre_line:',pre_line)
                    print('last_zs:',last_zs)
                    # con1 = last_line['start_price'] < last_line['end_price']
                    # if not con1:
                    #     fake_last_line = {}
                    #     fake_last_line['start_time'] = last_line['end_time']
                    #     fake_last_line['end_time'] = df['trade_time'].values[-1]
                    #     fake_last_line['start_price'] = last_line['end_price']
                    #     fake_last_line['end_price'] = p_last_close_price
                    #     lines_arr.append(fake_last_line)
                    # con2 = pre_line['end_time'] == last_zs['end_time']
                    # con3 = last_line['end_price'] > pre_line['start_price']
                    # con4 = o_last_line['end_price'] <= o_pre_line['start_price']
                    # if  con1 and con2  and con3 and con4:
                    # if last_line['start_price'] < last_line['end_price']:
                    #     continue
                    macd_area,min_diff,max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-1], data=df)
                    macd_area2,min_diff2,max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(date), freq=freq, seg=lines_arr[-3], data=df)
                    if last_line['start_price'] < last_line['end_price']:
                        if macd_area > macd_area2:
                            stocks.append(code)
                            trade_bc_percent = macd_area / macd_area2
                            delete_stock_zbs_l3_point(code=str(code), date=str(date), buy_type='buy1_new_up',
                                                      freq=freq)
                            add_zbs_point_l3_stock(code=str(code), date=str(date), trade_type='buy1_new_up',
                                                   freq=str(freq),
                                                   trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                                   pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                                   trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                                   trade_bc_percent=str(trade_bc_percent),
                                                   support_price=str(price_support_dict[code]))
                    else:
                        if macd_area > macd_area2:
                            stocks.append(code)
                            trade_bc_percent = macd_area2 / macd_area
                            delete_stock_zbs_l3_point(code=str(code), date=str(date), buy_type='buy1_new_up',
                                                      freq=freq)
                            add_zbs_point_l3_stock(code=str(code), date=str(date), trade_type='buy1_new_up',
                                                   freq=str(freq),
                                                   trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                                   pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                                   trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                                   trade_bc_percent=str(trade_bc_percent),
                                                   support_price=str(price_support_dict[code]))

                    break
        print('|||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||',stocks)
    except Exception as e:
        print(e)

def cal_stock_trade_state(date):
   tsds = TSDataSource()
   l3cl =  get_stock_zbs_point_l3_day_list(date=date)
   print('date:',date,'len:',len(l3cl))
   dateArr = tsds.getTradeDate(startDate=tsds.formatDateTS(date),endDate='20231024')[::-1]
   print(dateArr)
   index = 1
   for l3c in l3cl:
       code = l3c.code
       print('processing code:',code)
       if code != '002317.SZ':
           continue
       freq = l3c.freq
       date = l3c.date
       if 'sell' in l3c.trade_type:
           index = index + 1
           continue
       for d in dateArr:
           # if code != '600239.SH':
           #     continue
           next_trade_date = d
           current_date = tsds.formatDateDB(tsds.getPreTradeDate(next_trade_date))
           next_date = tsds.formatDateDB(next_trade_date)
           stocks = []
           price_support_dict = {}
           price_target_dict = {}
           price_zs_finished_dict = {}
           l3_price_cl = get_stock_zbs_point_l3_price_day_list(date=current_date)
           for l3cp in l3_price_cl:
               price_support_dict[l3c.code] = l3cp.support_price
               price_target_dict[l3c.code] = l3cp.target_price
               price_zs_finished_dict[l3c.code] = l3cp.is_zs_finished
           file_name = code + next_date + freq + '.csv'
           print('file_name:', file_name)
           full_file_name = 'E:\\sd_sell\\' + file_name
           if not os.path.exists((full_file_name)):

               df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                                          endDate=next_trade_date, freq=freq)
               df.to_csv(full_file_name)
               last_date = df['trade_date'].values[-1]
               last_date_df = df[df['trade_date'] == last_date]
               df = df.drop(last_date_df.index)
               df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, next_date, df, freq)
               last_line = lines_arr[-1]
               pre_line = lines_arr[-2]
               last_zs = eval(pro_a_arr[-1])
               if pre_line['end_time'] == last_zs['end_time']:
                   is_zs_finished = '0'
               else:
                   is_zs_finished = '1'

               if last_line['start_price'] < last_line['end_price'] < pre_line['start_price']:
                   support_price = min(pre_line['start_price'], pre_line['end_price'])
                   target_price = max(pre_line['start_price'], pre_line['end_price'])
               elif last_line['start_price'] > last_line['end_price'] > pre_line['start_price']:
                   support_price = min(pre_line['start_price'], pre_line['end_price'])
                   target_price = max(pre_line['start_price'], pre_line['end_price'])
               else:
                   support_price = min(last_line['start_price'], last_line['end_price'])
                   target_price = max(last_line['start_price'], last_line['end_price'])
               delete_stock_zbs_l3_price(code=str(code), date=str(current_date))
               add_zbs_point_l3_price_stock(code=str(code), date=str(current_date), support_price=str(support_price),
                                            target_price=str(target_price), is_zs_finished=str(is_zs_finished))

               price_support_dict[code] = str(support_price)
               price_target_dict[code] = str(target_price)
               price_zs_finished_dict[code] = str(is_zs_finished)

           # last_date_df = eshy.get_code_k_line(stockcode=code, freq=freq)
           for i in range(1, 239):
               df = pd.read_csv(full_file_name)
               last_date = df['trade_date'].values[-1]
               last_date_df = df[df['trade_date'] == last_date]
               df = df.drop(last_date_df.index)
               last_date_df_piece = last_date_df.head(i)
               # df = df.concat(last_date_df_piece)
               df = pd.concat([df, last_date_df_piece], ignore_index=True)
               if df['trade_time'].values[-1] < l3c.trade_time:
                   continue
               last_close_price = df['close'].values[-1]
               p_last_close_price = df['close'].values[-2]
               print('last_close:', last_close_price)
               print('price_target:', price_target_dict[code])
               print('price_suppoert:', price_support_dict[code])


               if last_close_price < float(price_support_dict[code]):
                   df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, next_date, df, freq)
                   last_line = lines_arr[-1]
                   last_zs = eval(pro_a_arr[-1])
                   pre_line = lines_arr[-2]
                   print('pre_line:', pre_line)
                   print('last_zs:', last_zs)
                   macd_area, min_diff, max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(current_date),
                                                                freq=freq,
                                                                seg=lines_arr[-1], data=df)
                   macd_area2, min_diff2, max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(current_date),
                                                                   freq=freq,
                                                                   seg=lines_arr[-3], data=df)
                   if macd_area < macd_area2:
                       trade_bc_percent = macd_area / macd_area2
                       delete_stock_zbs_l3_point(code=str(code), date=str(current_date), buy_type='sell_low_support', freq=freq)
                       add_zbs_point_l3_stock(code=str(code), date=str(current_date), trade_type='sell_low_support',
                                              freq=str(freq),
                                              trade_time=df['trade_time'].values[-1], last_line=str(''),
                                              pre_line=str(''), trade_price=str(df['close'].values[-1]),
                                              trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                              trade_bc_percent=str(trade_bc_percent),
                                              support_price=str(''))
                       break
               elif last_close_price >= float(price_target_dict[code]):
                   df1, lines_arr, pro_a_arr, tailsDict = buy_sell(code, next_date, df, freq)
                   last_line = lines_arr[-1]
                   last_zs = eval(pro_a_arr[-1])
                   pre_line = lines_arr[-2]
                   print('pre_line:', pre_line)
                   print('last_zs:', last_zs)
                   macd_area, min_diff, max_diff = cal_stock_ld(code=code, date=tsds.formatDateTS(current_date),
                                                                freq=freq,
                                                                seg=lines_arr[-1], data=df)
                   macd_area2, min_diff2, max_diff2 = cal_stock_ld(code=code, date=tsds.formatDateTS(current_date),
                                                                   freq=freq,
                                                                   seg=lines_arr[-3], data=df)
                   if last_line['start_price'] < last_line['end_price'] and last_close_price > last_line[
                       'start_price'] and last_close_price < float(last_zs['zg']):
                       if macd_area < macd_area2:
                           stocks.append(code)
                           trade_bc_percent = macd_area / macd_area2
                           delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='sell_bc_up',
                                                     freq=freq)
                           add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='sell_bc_up',
                                                  freq=str(freq),
                                                  trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                                  pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                                  trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                                  trade_bc_percent=str(trade_bc_percent),
                                                  support_price=str(float(last_zs['zg']) * 0.98))
                   elif last_line['start_price'] > last_line['end_price'] and last_close_price < last_line[
                       'start_price']:
                       if macd_area < macd_area2:
                           stocks.append(code)
                           trade_bc_percent = macd_area2 / macd_area
                           delete_stock_zbs_l3_point(code=str(code), date=str(next_date), buy_type='sell_bc_down',
                                                     freq=freq)
                           add_zbs_point_l3_stock(code=str(code), date=str(next_date), trade_type='sell_bc_down',
                                                  freq=str(freq),
                                                  trade_time=df['trade_time'].values[-1], last_line=str(last_line),
                                                  pre_line=str(pre_line), trade_price=str(df['close'].values[-1]),
                                                  trade_line_area1=str(macd_area), trade_line_area2=str(macd_area2),
                                                  trade_bc_percent=str(trade_bc_percent),
                                                  support_price=str(float(last_zs['zg']) * 0.98))

                   break



def filter_freq_buy_stocks2(date,next_date,growType,l2signal,l1freq):
    total_arr = []
    total_arr2 = []
    zstockscl = get_universe_day_stock_list_type_zs(date=date,growType=growType,l2signal=l2signal,l1freq=l1freq)
    tsds = TSDataSource()
    for zs in zstockscl:
        code = zs.code
        if code not in total_arr:
            total_arr.append(code)
            sd = {}
            sd['code'] = code
            sd['growType'] = growType
            total_arr2.append(sd)
    print('total_arr:', total_arr)
    print('total_arr2:',total_arr2)
    random.shuffle(total_arr2)
    t_count = 30
    filterRangeCount = len(total_arr2)
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    if t_count == 0:
        t_count = 1
    split_list = np.array_split(total_arr2, t_count)
    p = Pool(t_count)
    print('split_list:', split_list)
    process_list = []
    for s in split_list:
        p.apply_async(filter_freq_buy_stocks_p2, args=(date,tsds.formatDateTS(next_date),'1min',s))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')
    # print(total_arr)
def filter_freq_buy_stocks_p2(date,next_date,freq,codeArr):
    try:
        # eshy = ESHangYe()
        stocks = []

        tsds = TSDataSource()
        next_trade_date = next_date
        for zs in codeArr:
            code = zs['code']
            growType = zs['growType']

            file_name = code+date+freq+'.csv'
            print('file_name:',file_name)
            full_file_name = 'E:\\sd\\'+file_name
            if not os.path.exists((full_file_name)):

                df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(next_trade_date),
                                                    endDate=next_trade_date, freq=freq)
                df.to_csv(full_file_name)


            for i in range(1,239,5):
                df = pd.read_csv(full_file_name)
                last_date = df['trade_date'].values[-1]
                last_date_df = df[df['trade_date'] == last_date]
                df = df.drop(last_date_df.index)
                last_date_df_piece = last_date_df.head(i)
                # df = df.concat(last_date_df_piece)
                df = pd.concat([df, last_date_df_piece],ignore_index=True)
                new_l2_buy_list, pro_a, lines = w_buy_sell(code, date, df, freq)
                l2signal = ''
                if len(new_l2_buy_list) >= 0:
                    for bl in new_l2_buy_list:
                        if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                            continue
                        l2signal = bl['subType']
                    print('buy_type_1:', l2signal)
                    if l2signal == 'buy3':
                        stime = df['trade_time'].values[-1]
                        remove_signal_stock(code=str(code), date=str(date), freq=str(freq), type=str(l2signal),
                                         stime=str(stime),growType=str(growType))
                        add_signal_stock(code=str(code),date=str(date),freq=str(freq),type=str(l2signal),stime=str(stime),growType=str(growType))


        print('|||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||',stocks)
    except Exception as e:
        print(e)

def cal_stock_rise(date):
    total_arr = []
    zt = []
    zstockscl = get_stock_zbs_point_day_list(date=date)
    tsds = TSDataSource()
    for zs in zstockscl:
        code = zs.code
        if code not in total_arr:
            total_arr.append(code)
    for s in total_arr:
        next_trade_date = tsds.getNextTradeDate(tsds.formatDateTS(date))
        freq = 'D'
        df = tsds.getStockInfoFreq(code=s, startDate=tsds.getStartByEdate2(next_trade_date),
                                   endDate=next_trade_date, freq=freq)
        sr = (df['close'].values[-1] / df['close'].values[-2] -1)*100
        if sr > 9:
            zt.append(s)
        print('code:',s,'return:',sr)
    print(zt)
    return sr

if __name__ == "__main__":
    calculate_dif_dea_near_zero_with_dates(stock_code='002900.SZ',line_start_date='2025-04-10 15:00:00',date='20250514')