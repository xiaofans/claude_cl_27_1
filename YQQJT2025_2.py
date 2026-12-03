from db.basic.TransferUniverseModel import get_filter_lind_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
import time
import datetime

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

#######################2025###################################
from db.basic.DayRecordModel import get_day_record_freq_subtype
from ts_hx_finder_c1_cdb2 import make_fenxing
from ts_hx_finder_c1_cdb2 import buy_sell as c1_buy_sell
from db.basic.TwoLevelUniverseModel25 import create_stock_universe_item
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_list3
from db.basic.TwoLevelUniverseModel25 import remove_universe_stock
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_list2
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_list22
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_list2c1
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_list2c2
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_list2buy3
from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_checkbuy

from py_ts_macd_area3 import cal_macd_area
from py_ts_macd_area3 import cal_dif_cross_zero_times

from ts_hx_finder_c1_cdb2 import get_pivot
from ts_hx_finder_c1_cdb2 import restore_lines

from ts_hx_finder_c1_cdb2 import get_pivot
from ts_hx_finder_c1_cdb2 import restore_lines
from ts_hx_finder_c1_cdb2 import zs_arr_str

from db.basic.TwoLevelUniverseModel25 import get_universe_day_stock_checkbuy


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


def cook_cursor(cursor):
    code_arr = []
    dict_arr = []
    for c in cursor:
        if c.code not in code_arr:
            code_arr.append(c.code)
            dict = {}
            dict['code'] = c.code
            dict['date'] = c.date
            dict['freq'] = c.freq
            dict['type'] = c.type
            dict_arr.append(dict)
    return dict_arr


def str_to_date(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").timetuple())
    return date_ts


def str_to_date3(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y%m%d").timetuple())
    return date_ts


def str_to_date2(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d").timetuple())
    return date_ts


def filter_stocks_multiprocess(date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()
    # l1 not grow
    # stock_l1_cursor = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1, freq=freq_l1)
    stock_l1_cursor = get_universe_day_stock_checkbuy(date=date, type='trend_buy2')
    stock_l1_dict = cook_cursor(stock_l1_cursor)
    random.shuffle(stock_l1_dict)
    t_count = 16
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
        p.apply_async(filter_stocks, args=(s, date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def check_filter_stocks_multi_process(date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date):
    tsds = TSDataSource()
    dateArr = [date]
    all_stocks_list = []
    un_filter_stock_list = []
    filter_stock_list = []
    print('date:', date)
    dateDB = date
    # stock_list = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1, freq=freq_l1)
    stock_list = get_universe_day_stock_checkbuy(date=date, type='trend_buy2')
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
    filtered_c_list = get_universe_day_stock_list3(date=dateDB, freq=freq_l1, type=type_l1)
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
    t_count = 12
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
            p.apply_async(filter_stocks, args=(s, date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date))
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


def filter_stocks(s, date, freq_l1, freq_l2, freq_l3, freq_l4, type_l1, pre_trade_date):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()
    # l1 not grow
    for dict in s:
        print('l1_info:', dict)
        code = dict['code']
        # if code != '000028.SZ':
        #     continue
        try:
            l1Rise, l1GrowLineSize, l1GrowZSSize, l1UpForce, l2Signal, l2GrowType, l2GrowLineSize, l2GrowZSSize, macdNearZero, l2_macd_signal, l2_bc_rate, l2_last_macd, l0_trend, l0_trend_first_3buy, l1_last_zs_size, l1_dif_cross_zero_times, l1_dif_cross_zero_last_time, check_buy_signal, macd_gold_cross_dif_above_zero_times, macd_gold_cross_diff_above_zero_time_arr, \
                lineMacdArea, bcLines, trendLineMacdArea, trendBcLines, upNotbcLines, upLineMacdArea, upNotbcLineSize, l2LastLineTrend, l2LastUpLineStartPrice, l2LastLineFinished, l2UpGrowLineSize, l2UpGrowZSSize, l2TwoZSDown, l2TwoZSUp = analysis_zss(
                code=code, date=date, freq_l1=freq_l1, pre_trade_date=pre_trade_date)
            remove_universe_stock(code=str(code), date=str(date), freq=str(freq_l1),
                                  type=str(type_l1))
            create_stock_universe_item(code=str(code), date=str(date), type=str(type_l1), freq=str(freq_l1),
                                       l1Rise=str(l1Rise), l1GrowLineSize=str(l1GrowLineSize),
                                       l1GrowZSSize=str(l1GrowZSSize), l1UpForce=str(l1UpForce), l2Signal=str(l2Signal),
                                       l2GrowType=str(l2GrowType), l2GrowLineSize=str(l2GrowLineSize),
                                       l2GrowZSSize=str(l2GrowZSSize), macdNearZero=str(macdNearZero),
                                       l2BCRate=str(l2_bc_rate), l2MacdSignal=str(l2_macd_signal),
                                       l2LastMacd=str(l2_last_macd),
                                       l0_trend=str(l0_trend), l0_trend_first_3buy=str(l0_trend_first_3buy),
                                       l1_last_zs_size=str(l1_last_zs_size),
                                       l1DifCrossZeroTimes=str(l1_dif_cross_zero_times),
                                       l1DifCrossZeroLastTime=str(l1_dif_cross_zero_last_time),
                                       checkBuySignal=str(check_buy_signal),
                                       l1MacdGoldDifAboveZeroTimes=str(macd_gold_cross_dif_above_zero_times),
                                       l1MacdGoldDifAboveZeroLastTime=str(macd_gold_cross_diff_above_zero_time_arr),
                                       lineMacdArea=str(lineMacdArea),
                                       bcLines=str(bcLines),
                                       trendLineMacdArea=str(trendLineMacdArea),
                                       trendBcLines=str(trendBcLines),
                                       upNotbcLines=str(upNotbcLines),
                                       upLineMacdArea=str(upLineMacdArea),
                                       upNotbcLinesSize=str(upNotbcLineSize),
                                       l2LastLineTrend=str(l2LastLineTrend),
                                       l2LastUpLineStartPrice=str(l2LastUpLineStartPrice),
                                       l2LastLineFinished=str(l2LastLineFinished),
                                       l2UpGrowLineSize=str(l2UpGrowLineSize),
                                       l2UpGrowZSSize=str(l2UpGrowZSSize),
                                       l2TwoZSDown=str(l2TwoZSDown),
                                       l2TwoZSUp=str(l2TwoZSUp)
                                       )
        except Exception as e:
            traceback.print_exc()
            continue


def analysis_zss(code, date, freq_l1, pre_trade_date):
    tsds = TSDataSource()
    l1Rise = ''
    l1GrowLineSize = ''
    l1GrowZSSize = ''
    l1UpForce = ''
    l2signal = ''
    l2GrowType = ''
    l2GrowLineSize = ''
    l2GrowZSSize = ''
    macdNearZero = ''
    l2_last_macd = ''
    l2_bc_rate = ''
    l2_macd_signal = ''
    l0_trend = ''
    l0_trend_first_3buy = ''
    l1_last_zs_size = '0'
    l2_dif_cross_zero_times = 0
    l2_dif_cross_zero_last_time = ''
    check_buy_signal = ''
    l2UpGrowLineSize = ''
    l2UpGrowZSSize = ''
    # 二中枢下降三买
    l2TwoZSDown = ''
    # 二中枢上涨二买，一买
    l2TwoZSUp = ''
    l1_dif_cross_zero_times = ''
    l1_dif_cross_zero_last_time = ''
    macd_gold_cross_dif_above_zero_times = ''
    macd_gold_cross_diff_above_zero_time_arr = ''
    lineMacdArea = ''
    bcLines = ''
    trendLineMacdArea = ''
    trendBcLines = ''
    upNotbcLines = ''
    upLineMacdArea = ''
    upNotbcLineSize = ''
    l2LastLineTrend = ''
    l2LastUpLineStartPrice = ''
    l2LastLineFinished= ''

    dft = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2), date,
                                 '1min', 12)
    dft = dft.dropna().reset_index()
    freq = '1min'
    print('Start make fenxing')
    fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
    print('end make fenxing')
    fx_df_0 = fx_df.copy()
    fx_df_1 = fx_df.copy()
    fx_df_2 = fx_df.copy()
    fx_df_3 = fx_df.copy()
    df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0, lines=[])
    df1_l1, lines_l1, pro_a_l1, trails_l1, buy_list_l1 = c1_buy_sell(code=code, date=date, dft=fx_df_1, freq=freq,
                                                                     level=1,
                                                                     lines=lines)
    df1_l2, lines_l2, pro_a_l2, trails_l2, buy_list_l2 = c1_buy_sell(code=code, date=date, dft=fx_df_2, freq=freq,
                                                                     level=2,
                                                                     lines=lines_l1)
    df1_l3, lines_l3, pro_a_l3, trails_l3, buyList_l3 = c1_buy_sell(code=code, date=date, dft=fx_df_3,
                                                                    freq=freq, level=3,
                                                                    lines=lines_l2)

    #日线小于3段 不做
    if len(lines_l3) < 3:
        return l1Rise, l1GrowLineSize, l1GrowZSSize, l1UpForce, l2signal, l2GrowType, l2GrowLineSize, l2GrowZSSize, macdNearZero, l2_macd_signal, \
            l2_bc_rate, l2_last_macd, l0_trend, l0_trend_first_3buy, l1_last_zs_size, l1_dif_cross_zero_times, \
            l1_dif_cross_zero_last_time, check_buy_signal, macd_gold_cross_dif_above_zero_times, macd_gold_cross_diff_above_zero_time_arr, \
            lineMacdArea, bcLines, trendLineMacdArea, trendBcLines, upNotbcLines, upLineMacdArea, upNotbcLineSize, l2LastLineTrend, \
            l2LastUpLineStartPrice, l2LastLineFinished, l2UpGrowLineSize, l2UpGrowZSSize, l2TwoZSDown, l2TwoZSUp
    if len(pro_a_l2) >= 2:
        last_l2_zs = eval(pro_a_l2[-1])
        pre_l2_zs = eval(pro_a_l2[-2])
        if float(last_l2_zs['zd']) < float(pre_l2_zs['zd']) and float(last_l2_zs['zg']) < float(pre_l2_zs['zg']):
            l2TwoZSDown = '1'
        else:
            l2TwoZSDown = '0'
    if len(pro_a_l2) >= 3:
        last_l2_zs = eval(pro_a_l2[-1])
        last2_l2_zs = eval(pro_a_l2[-2])
        last3_l2_zs = eval(pro_a_l2[-3])
        con1 = float(last2_l2_zs['zd']) < float(last3_l2_zs['zd']) and float(last_l2_zs['zg']) < float(
            last3_l2_zs['zg'])
        con2 = float(last2_l2_zs['zd']) < float(last_l2_zs['zd']) and float(last2_l2_zs['zg']) < float(last_l2_zs['zg'])
        if con1 and con2:
            l2TwoZSUp = '1'
        else:
            l2TwoZSUp = '0'

    if len(lines_l3) == 0 or lines_l3[-1]['start_price'] > lines_l3[-1]['end_price']:
        day_level_last_line = lines_l2[-2]
        l1Rise = str('0')
        l1UpForce = str('0')
        l0_trend = 'down'
        l0_trend_first_3buy = '1'
    else:
        day_level_last_line = lines_l3[-1]
        l1Rise = str(round((day_level_last_line['end_price'] / day_level_last_line['start_price'] - 1) * 100, 2))
        l1UpForce = str(seg_force(day_level_last_line))
        l0_trend = 'up'

    # 线段
    new_30min_level_lines = analysis_lines25('30min', day_level_last_line, lines_l2)
    l1GrowLineSize = str(len(new_30min_level_lines))

    # 中枢
    new_30min_zs = analysis_zs25('30min', day_level_last_line, pro_a_l2)
    l1GrowZSSize = str(len(new_30min_zs))
    if l0_trend == 'up':
        if analysis_is_first_3buy(day_level_last_line, pro_a_l2, new_30min_level_lines):
            l0_trend_first_3buy = '11'
    if len(pro_a_l2) > 0:
        l1_last_zs_size = str(eval(pro_a_l2[-1])['size'])
    # l2 基本买卖信号
    # new_l2_buy_list = buy_list_l1
    # if len(new_l2_buy_list) >= 0:
    #     for bl in new_l2_buy_list:
    #         if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
    #             continue
    #         l2signal = bl['subType']
    #     print('buy_type_1:', l2signal)
    #     if l2signal == '':
    #         for bl in new_l2_buy_list:
    #             l2signal = bl['subType']
    #     print('buy_type_2:', l2signal)

    # l1 买点信号二次判断
    new_check_buy_list = buy_list_l2
    if len(new_check_buy_list) >= 0:
        for bl in new_check_buy_list:
            if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                continue
            check_buy_signal = bl['subType']
        print('check_buy_signal_1:', check_buy_signal)
        if check_buy_signal == '':
            for bl in new_check_buy_list:
                check_buy_signal = bl['subType']
        print('check_buy_signal_2:', check_buy_signal)

    lday_level_last_line = lines_l3[-1]
    lday_level_last_pre_line = lines_l3[-2]
    # 30min线段
    new_30min_level_lines = analysis_lines25('30min', lday_level_last_line, lines_l2)
    new_30min_level_lines_re = restore_lines(new_30min_level_lines[::-1])
    # 同级别重构中枢
    re_generate_new_30min_zs_arr, a = get_pivot(new_30min_level_lines_re)
    zs_arr = zs_arr_str(re_generate_new_30min_zs_arr, fx_df_3)

    new_30min_level_pre_lines = analysis_lines252('30min', lday_level_last_pre_line, lines_l2)
    new_30min_level_pre_lines_re = restore_lines(new_30min_level_pre_lines[::-1])
    # 同级别重构中枢
    re_generate_new_30min_pre_zs_arr, pre_a = get_pivot(new_30min_level_pre_lines_re)
    pre_zs_arr = zs_arr_str(re_generate_new_30min_pre_zs_arr, fx_df_3)
    if len(zs_arr) == 0:
            lday_level_last_line = lines_l3[-2]
            lday_level_last_pre_line = lines_l3[-3]
            new_30min_level_lines = analysis_lines25('30min', lday_level_last_line, lines_l2)
            print('re_generate_new_30min_zs___________________________________________________:')
            new_30min_level_lines_re = restore_lines(new_30min_level_lines[::-1])
            # 同级别重构中枢
            re_generate_new_30min_zs_arr, a = get_pivot(new_30min_level_lines_re)
            zs_arr = zs_arr_str(re_generate_new_30min_zs_arr, fx_df_3)

            new_30min_level_pre_lines = analysis_lines252('30min', lday_level_last_pre_line, lines_l2)
            new_30min_level_pre_lines_re = restore_lines(new_30min_level_pre_lines[::-1])
            # 同级别重构中枢
            re_generate_new_30min_pre_zs_arr, pre_a = get_pivot(new_30min_level_pre_lines_re)
            pre_zs_arr = zs_arr_str(re_generate_new_30min_pre_zs_arr, fx_df_3)


    # 只做1中枢二买三买
    if len(zs_arr) == 1 and len(pre_zs_arr) >= 1  and lday_level_last_line['start_price']<lday_level_last_line['end_price']:
        # 三买
        zs_dict = zs_arr[0]
        sub_zs = eval(zs_dict)
        start_line_lindex = sub_zs['start_index']
        end_line_index = sub_zs['end_index']
        start_line = None
        end_line = None
        for re_line in new_30min_level_lines:
            if int(re_line['end_index']) == int(start_line_lindex):
                if re_line['start_price'] < re_line['end_price']:
                    print('start line:', re_line)
                    start_line = re_line
            if int(re_line['start_index']) == int(end_line_index):
                if re_line['start_price'] < re_line['end_price']:
                    print('end_line:', re_line)
                    end_line = re_line
        # 第一段为趋势
        pre_last_zs_dict = pre_zs_arr[-1]
        pre_sub_zs = eval(pre_last_zs_dict)
        #中枢上移
        isZSGrowingUp = False
        if float(sub_zs['zg']) > float(pre_sub_zs['zg']):
            isZSGrowingUp = True
        print("isZSGroingUp:",isZSGrowingUp,'pre_sub_zs:',str(pre_sub_zs),'sub_zs:',str(sub_zs))
        # trend_index = -1
        # trend_pre_line = None
        # trend_line = None
        # trend_next_line = None
        # isFirstLineTrend = False
        # while True:
        #     if abs(trend_index) > len(lines_l2) - 1:
        #         break
        #     if start_line is None:
        #         break
        #     if lines_l2[trend_index]['start_index'] == start_line['start_index']:
        #         trend_line = lines_l2[trend_index]
        #         trend_pre_line = lines_l2[trend_index - 1]
        #         trend_next_line = lines_l2[trend_index + 1]
        #         print('trend_pre_line:', str(trend_pre_line))
        #         print('trend_line:',str(trend_line))
        #         print('trend_next_line:', str(trend_next_line))
        #         break
        #     trend_index = trend_index - 1
        # if trend_line is not None:
        #     trend_con1 = trend_line['start_price'] < trend_line['end_price']
        #     trend_con2 = trend_line['end_price'] > trend_pre_line['start_price']
        #     trend_con3 = trend_line['end_price'] > trend_next_line['end_price']
        #     trend_con4 = trend_next_line['end_price'] > trend_pre_line['start_price']
        #     isFirstLineTrend = trend_con1 and trend_con2 and trend_con3 and trend_con4
        #     print('trend_con1:',trend_con1,'trend_con2:',trend_con2,'trend_con3:',trend_con3,'trend_con4:',trend_con4)
        if not isZSGrowingUp:
            return l1Rise, l1GrowLineSize, l1GrowZSSize, l1UpForce, l2signal, l2GrowType, l2GrowLineSize, l2GrowZSSize, macdNearZero, l2_macd_signal, \
                l2_bc_rate, l2_last_macd, l0_trend, l0_trend_first_3buy, l1_last_zs_size, l1_dif_cross_zero_times, \
                l1_dif_cross_zero_last_time, check_buy_signal, macd_gold_cross_dif_above_zero_times, macd_gold_cross_diff_above_zero_time_arr, \
                lineMacdArea, bcLines, trendLineMacdArea, trendBcLines, upNotbcLines, upLineMacdArea, upNotbcLineSize, l2LastLineTrend, \
                l2LastUpLineStartPrice, l2LastLineFinished, l2UpGrowLineSize, l2UpGrowZSSize, l2TwoZSDown, l2TwoZSUp
        if start_line is not None and end_line is not None:
            if start_line['start_price'] < start_line['end_price'] and end_line['start_price'] < end_line['end_price']:
                l30min_level_last_line = lines_l2[-1]
                # 5min线段
                new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
                # 线段初步完成
                con1 = len(new_5min_level_lines) >= 3
                # 下降
                con2 = l30min_level_last_line['start_price'] > l30min_level_last_line['end_price']
                # 高出中枢
                l30min_level_last_line2 = lines_l2[-2]
                con3_1 = l30min_level_last_line2['start_index'] == end_line['start_index'] and l30min_level_last_line2[
                    'end_index'] == end_line['end_index']
                con3_2 = float(l30min_level_last_line2['end_price']) > float(sub_zs['zg'])
                con3 = con3_1 and con3_2

                # 不跌破中枢
                con4 = float(l30min_level_last_line['end_price']) > float(sub_zs['zg'])

                # 非背驰向上
                start_line_macd_area, start_line_last_macd_value = cal_macd_area(stock_code=code, line=start_line,
                                                                                 cal_freq='30min', date=date)
                end_line_macd_area, end_line_last_macd_value = cal_macd_area(stock_code=code, line=end_line,
                                                                             cal_freq='30min', date=date)
                con5 = end_line_macd_area / start_line_macd_area > 1
                bc_percent = (end_line_macd_area / start_line_macd_area - 1) * 100



                if con1 and con2 and con3 and con4 and con5:
                    check_buy_signal = 'trend_buy3'
                    l2_bc_rate = bc_percent
                print('code:', code, 'con1:', con1, 'con2:', con2, 'con3:', con3, 'con4:', con4, 'con5:', con5,
                      'bc_percent:', bc_percent, 'buy_signal:', check_buy_signal)
        # 二买/类二买 不考虑中枢扩张
        l30min_level_last_line = lines_l2[-1]
        l30min_level_last_line2 = lines_l2[-2]
        # 5min线段
        new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
        # 线段初步完成
        con1 = len(new_5min_level_lines) >= 3
        # 下降
        con2 = l30min_level_last_line['start_price'] > l30min_level_last_line['end_price']
        con3 = l30min_level_last_line2['start_price'] == float(sub_zs['dd']) and l30min_level_last_line2['end_price'] <= float(sub_zs['gg'])
        con4 = float(sub_zs['size']) == 3
        con5 = start_line['start_price'] == float(sub_zs['gg'])
        if con1 and con2 and con3 and con4 and con5:
            if float(sub_zs['dd']) <= l30min_level_last_line['end_price']:
                check_buy_signal = 'trend_buy2'
            else:
                check_buy_signal = 'trend_buy1'
    else:
        return l1Rise, l1GrowLineSize, l1GrowZSSize, l1UpForce, l2signal, l2GrowType, l2GrowLineSize, l2GrowZSSize, macdNearZero, l2_macd_signal, \
            l2_bc_rate, l2_last_macd, l0_trend, l0_trend_first_3buy, l1_last_zs_size, l1_dif_cross_zero_times, \
            l1_dif_cross_zero_last_time, check_buy_signal, macd_gold_cross_dif_above_zero_times, macd_gold_cross_diff_above_zero_time_arr, \
            lineMacdArea, bcLines, trendLineMacdArea, trendBcLines, upNotbcLines, upLineMacdArea, upNotbcLineSize, l2LastLineTrend,\
            l2LastUpLineStartPrice, l2LastLineFinished, l2UpGrowLineSize, l2UpGrowZSSize, l2TwoZSDown, l2TwoZSUp

    l30min_level_last_line = lines_l2[-1]
    l30min_level_pre_line = lines_l2[-1]
    l30min_level_last_line = lines_l2[-1]
    # 5min线段
    new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
    if len(new_5min_level_lines) < 3:
        l30min_level_last_line = lines_l2[-2]
        new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
        print('contact 5min lines:', len(new_5min_level_lines))

    # 同级别重构中枢
    new_5min_level_lines_re = restore_lines(new_5min_level_lines[::-1])
    re_generate_new_5min_zs_arr, a = get_pivot(new_5min_level_lines_re)

    l2GrowLineSize = str(len(new_5min_level_lines))
    l2GrowZSSize = str(len(re_generate_new_5min_zs_arr))

    l5min_level_last_line = lines_l1[-1]
    # 1min线段
    new_1min_level_lines = analysis_lines25('1min', l5min_level_last_line, lines)
    # if len(new_1min_level_lines) < 3:
    #     l5min_level_last_line = lines_l1[-2]
    #     new_1min_level_lines = analysis_lines25('1min', l5min_level_last_line, lines)
    #     print('contact 1min lines:', len(new_1min_level_lines))

    # 同级别重构中枢
    new_1min_level_lines_re = restore_lines(new_1min_level_lines[::-1])
    re_generate_new_1min_zs_arr, a = get_pivot(new_1min_level_lines_re)
    print('re_generate_new_1min_zs___________________________________________________:')

    sub2_zs_arr = zs_arr_str(re_generate_new_1min_zs_arr, fx_df_3)
    for sub_zs_dict in sub2_zs_arr:
        sub_zs = eval(sub_zs_dict)
        start_line_lindex = int(sub_zs['start_index'])
        end_line_index = int(sub_zs['end_index'])
        for re_line in new_1min_level_lines:
            if int(re_line['start_index']) == int(start_line_lindex):
                if re_line['start_price'] > re_line['end_price']:
                    print('start line:', re_line)
            if int(re_line['end_index']) == int(start_line_lindex):
                if re_line['start_price'] > re_line['end_price']:
                    print('start line:', re_line)

            if int(re_line['start_index']) == int(end_line_index):
                if re_line['start_price'] > re_line['end_price']:
                    print('end_line:', re_line)
            if int(re_line['end_index']) == int(end_line_index):
                if re_line['start_price'] > re_line['end_price']:
                    print('end_line:', re_line)
    # 计算5分钟买点
    # 类1买
    if len(new_5min_level_lines) == 3:
        last_1_line = new_5min_level_lines[0]
        last_3_line = new_5min_level_lines[2]
        # 新低
        con1 = last_1_line['end_price'] < last_3_line['end_price']
        # 趋势成立
        con2 = len(re_generate_new_1min_zs_arr) >= 1
        # 背驰
        macd_area_1_line, last_macd_value_1_line = cal_macd_area(stock_code=code, line=last_1_line, date=date,
                                                                 cal_freq='30min')
        macd_area_3_line, last_macd_value_3_line = cal_macd_area(stock_code=code, line=last_3_line, date=date,
                                                                 cal_freq='30min')
        # l2_bc_rate = macd_area_1_line / macd_area_3_line
        con3 = False
        if macd_area_1_line / macd_area_3_line < 1:
            con3 = True
        if con1 and con2 and con3:
            l2signal = 'buy1_like'
    # 1中枢 1买
    if len(re_generate_new_5min_zs_arr) == 1:
        print('re_generate_new_5min_zs___________________________________________________:')
        sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr, fx_df_3)
        zs1 = eval(sub_zs_arr[0])
        zs1_dd = float(zs1['dd'])
        for sub_zs_dict in sub_zs_arr:
            sub_zs = eval(sub_zs_dict)
            start_line_lindex = sub_zs['start_index']
            end_line_index = sub_zs['end_index']
            for re_line in new_5min_level_lines:
                if int(re_line['start_index']) == int(start_line_lindex):
                    if re_line['start_price'] > re_line['end_price']:
                        print('start line:', re_line)
                        start_zs_line = re_line
                if int(re_line['end_index']) == int(start_line_lindex):
                    if re_line['start_price'] > re_line['end_price']:
                        print('start line:', re_line)
                        start_zs_line = re_line
                if int(re_line['start_index']) == int(end_line_index):
                    if re_line['start_price'] > re_line['end_price']:
                        print('end_line:', re_line)
                        end_zs_line = re_line
                if int(re_line['end_index']) == int(end_line_index):
                    if re_line['start_price'] > re_line['end_price']:
                        print('end_line:', re_line)
                        end_zs_line = re_line
            con1 = end_zs_line['end_price'] < zs1_dd
            con2 = len(re_generate_new_1min_zs_arr) >= 1
            macd_area_start_zs_line, last_macd_value_start_zs_line = cal_macd_area(stock_code=code, line=start_zs_line,
                                                                                   date=date, cal_freq='30min')
            macd_area_end_zs_line, last_macd_value_end_zs_line = cal_macd_area(stock_code=code, line=end_zs_line,
                                                                               date=date, cal_freq='30min')
            # l2_bc_rate = macd_area_end_zs_line / macd_area_start_zs_line
            con3 = False
            if macd_area_end_zs_line / macd_area_start_zs_line < 1:
                con3 = True
            l2_last_line = new_5min_level_lines[0]
            con4 = end_zs_line['start_index'] == l2_last_line['start_index']
            if con1 and con2 and con3 and con4:
                l2signal = 'buy1'

    # 1中枢2买
    if len(re_generate_new_5min_zs_arr) == 1:
        last_1_line = new_5min_level_lines[0]
        last_3_line = new_5min_level_lines[2]
        sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr, fx_df_3)
        zs1 = eval(sub_zs_arr[0])
        zs1_dd = float(zs1['dd'])
        start_line_lindex = zs1['start_index']
        end_line_index = zs1['end_index']
        con1_1 = last_1_line['start_price'] > last_1_line['end_price']
        con1_2 = float(last_1_line['end_price']) > zs1_dd
        con1_3 = len(new_1min_level_lines_re) >= 3
        con1_4 = int(last_1_line['start_index']) == int(end_line_index)
        con1_5 = float(last_3_line['end_price']) == zs1_dd
        con1 = con1_1 and con1_2 and con1_3 and con1_4 and con1_5
        # macd_area_last_1_line, macd_value_last_1_line = cal_macd_area(stock_code=code, line=last_1_line,
        #                                                                        date=date, cal_freq='1min')
        # macd_area_last_3_line, macd_value_last_3_line = cal_macd_area(stock_code=code, line=last_3_line, date=date,
        #                                                                   cal_freq='1min')
        con2 = True
        # buy2暂时不考虑背驰
        # if macd_area_last_1_line / macd_area_last_3_line < 1:
        #     con2 = True

        if con1 and con2:
            l2signal = 'buy2'

    # 1中枢3买
    if len(re_generate_new_5min_zs_arr) == 1:
        last_1_line = new_5min_level_lines[0]
        last_2_line = new_5min_level_lines[1]
        last_3_line = new_5min_level_lines[2]
        last_4_line = new_5min_level_lines[3]
        sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr, fx_df_3)
        zs1 = eval(sub_zs_arr[0])
        zs1_gg = float(zs1['gg'])
        zs1_zg = float(zs1['zg'])
        start_line_lindex = zs1['start_index']
        end_line_index = zs1['end_index']
        con1_1 = last_1_line['start_price'] > last_1_line['end_price']
        con1_2 = float(last_2_line['end_price']) > zs1_gg
        con1_3 = len(new_1min_level_lines_re) >= 3
        con1_4 = int(last_2_line['start_index']) == int(end_line_index)
        con1_5 = float(last_1_line['end_price']) > zs1_zg
        con1 = con1_1 and con1_2 and con1_3 and con1_4 and con1_5
        macd_area_last_1_line, macd_value_last_1_line = cal_macd_area(stock_code=code, line=last_2_line,
                                                                      date=date, cal_freq='30min')
        macd_area_last_3_line, macd_value_last_3_line = cal_macd_area(stock_code=code, line=last_4_line, date=date,
                                                                      cal_freq='30min')
        if macd_area_last_3_line == 0:
            macd_area_last_3_line = macd_area_last_1_line
        con2 = False
        if macd_area_last_1_line != 0:
            if macd_area_last_1_line / macd_area_last_3_line > 1:
                con2 = True
        if con1 and con2:
            l2signal = 'buy3'
    print(
        '============================================================================================================')
    print('code:', code, 'l2signal:', l2signal)
    print(
        '============================================================================================================')

    macdNearZero, macdDifDeaNearZero, goldCross = cal_signals(code=code, date=date, pre_trade_date=pre_trade_date)
    macdNearZero = str(macdNearZero)

    l1_dif_cross_zero_times, l1_dif_cross_zero_last_time, macd_gold_cross_dif_above_zero_times, macd_gold_cross_diff_above_zero_time_arr = cal_dif_cross_zero_times(
        stock_code=code, line=lines_l2[-1],
        cal_freq='30min', date=date)

    lineMacdArea = cal_pz_line_macd_area(code=code, cal_freq='1min', date=date,
                                         new_5min_level_lines=new_5min_level_lines, upOrDown=0)
    upLineMacdArea = cal_pz_line_macd_area(code=code, cal_freq='1min', date=date,
                                           new_5min_level_lines=new_5min_level_lines, upOrDown=1)
    bcLines = find_pz_bc_lines(code=code, cal_freq='1min', date=date, new_5min_level_lines=new_5min_level_lines,
                               upOrDown=0)
    upNotbcLines = find_pz_not_bc_lines(code=code, cal_freq='1min', date=date,
                                        new_5min_level_lines=new_5min_level_lines, upOrDown=1)
    trendLineMacdArea = ''  # cal_trend_macd_area(code=code,cal_freq='1min',date=date,new_5min_zs=new_5min_zs,new_5min_level_lines=new_5min_level_lines,upOrDown=0)
    trendBcLines = ''  # find_trend_bc_line(code=code,cal_freq='1min',date=date,new_5min_zs=new_5min_zs,new_5min_level_lines=new_5min_level_lines,upOrDown=0)
    print('lineMacdArea:', lineMacdArea)
    print('bcLines:', bcLines)
    # print('trendLineMacdArea:',trendLineMacdArea)
    # print('trendBcLines:',trendBcLines)
    print('upNotbcLines:', upNotbcLines)
    print('upLineMacdArea:', upLineMacdArea)
    l2_5min_last_line = new_5min_level_lines[0]
    upNotbcLineSize = len(upNotbcLines)
    l2LastLineTrend = ''
    if l2_5min_last_line['start_price'] > l2_5min_last_line['end_price']:
        l2LastLineTrend = 'down'
    else:
        l2LastLineTrend = 'up'
    l2LastUpLineStartPrice = l2_5min_last_line['start_price']
    l2LastLineFinished = '0'
    l2_last_line_new_1min_level_lines = analysis_lines25('1min', l2_5min_last_line, lines)
    if len(l2_last_line_new_1min_level_lines) >= 3:
        l2LastLineFinished = '1'

    return l1Rise, l1GrowLineSize, l1GrowZSSize, l1UpForce, l2signal, l2GrowType, l2GrowLineSize, l2GrowZSSize, macdNearZero, l2_macd_signal, \
        l2_bc_rate, l2_last_macd, l0_trend, l0_trend_first_3buy, l1_last_zs_size, l1_dif_cross_zero_times, \
        l1_dif_cross_zero_last_time, check_buy_signal, macd_gold_cross_dif_above_zero_times, macd_gold_cross_diff_above_zero_time_arr, lineMacdArea, bcLines, trendLineMacdArea, trendBcLines, upNotbcLines, upLineMacdArea, upNotbcLineSize, l2LastLineTrend, l2LastUpLineStartPrice, l2LastLineFinished, l2UpGrowLineSize, l2UpGrowZSSize, l2TwoZSDown, l2TwoZSUp


def zs_to_str(zs_arr):
    print('zs_arr_size:', len(zs_arr))
    for zs in zs_arr:
        print('zs_size:', zs.size)
        print('zd:', zs.zd)
        print('zg:', zs.zg)
        print('dd', zs.dd)
        print('gg:', zs.gg)


# 1up 0down
def find_pz_bc_lines(code, cal_freq, date, new_5min_level_lines, upOrDown):
    line_macd_area_dict = cal_pz_line_macd_area(code=code, cal_freq=cal_freq, date=date,
                                                new_5min_level_lines=new_5min_level_lines, upOrDown=upOrDown)
    bc_line_index_list = []
    previous_key = None
    previous_value = None

    for key, value in line_macd_area_dict.items():
        if previous_key is not None:
            # 在这里进行对比
            print(f"前一个: key={previous_key}, value={previous_value}")
            print(f"当前的: key={key}, value={value}")
            if abs(previous_value['macd_area']) > 0 and value['macd_area'] / previous_value['macd_area'] < 1:
                dict = {}
                dict['bc_ld'] = value['macd_area'] / previous_value['macd_area']
                dict['current_line_index'] = key
                dict['prev_line_index'] = previous_key
                dict['current_line_macd_area_value'] = value
                dict['prev_line_macd_area_value'] = previous_value
                bc_line_index_list.append(dict)
        previous_key = key
        previous_value = value
    return bc_line_index_list


def find_pz_not_bc_lines(code, cal_freq, date, new_5min_level_lines, upOrDown):
    line_macd_area_dict = cal_pz_line_macd_area(code=code, cal_freq=cal_freq, date=date,
                                                new_5min_level_lines=new_5min_level_lines, upOrDown=upOrDown)
    not_bc_line_index_list = []
    previous_key = None
    previous_value = None

    for key, value in line_macd_area_dict.items():
        if previous_key is not None:
            # 在这里进行对比
            print(f"前一个: key={previous_key}, value={previous_value}")
            print(f"当前的: key={key}, value={value}")
            print(f"当前的: key={key}, value={value}")
            if abs(previous_value['macd_area']) > 0 and value['macd_area'] / previous_value['macd_area'] > 1:
                dict = {}
                dict['not_bc_ld'] = value['macd_area'] / previous_value['macd_area']
                dict['current_line_index'] = key
                dict['prev_line_index'] = previous_key
                dict['current_line_macd_area_value'] = value
                dict['prev_line_macd_area_value'] = previous_value
                not_bc_line_index_list.append(dict)
        previous_key = key
        previous_value = value
    return not_bc_line_index_list


def cal_pz_line_macd_area(code, cal_freq, date, new_5min_level_lines, upOrDown):
    line_macd_area_total_dict = {}
    index = -1
    while (True):
        if abs(index) > len(new_5min_level_lines):
            break
        line = new_5min_level_lines[index]
        if upOrDown == 0:
            if line['start_price'] > line['end_price']:
                macd_area, last_macd_value = cal_macd_area(stock_code=code, line=line, cal_freq=cal_freq,
                                                           date=date)
                line_macd_area_dict = {}
                line_macd_area_dict['macd_area'] = macd_area
                line_macd_area_dict['last_macd'] = last_macd_value
                line_macd_area_dict['start_time'] = line['start_time']
                line_macd_area_dict['end_time'] = line['end_time']
                line_macd_area_dict['start_price'] = line['start_price']
                line_macd_area_dict['end_price'] = line['end_price']
                line_macd_area_total_dict[abs(index)] = line_macd_area_dict
        elif upOrDown == 1:
            if line['start_price'] < line['end_price']:
                up_macd_area, up_last_macd_value = cal_macd_area(stock_code=code, line=line, cal_freq=cal_freq,
                                                                 date=date)
                up_line_macd_area_dict = {}
                up_line_macd_area_dict['macd_area'] = up_macd_area
                up_line_macd_area_dict['last_macd'] = up_last_macd_value
                up_line_macd_area_dict['start_time'] = line['start_time']
                up_line_macd_area_dict['end_time'] = line['end_time']
                up_line_macd_area_dict['start_price'] = line['start_price']
                up_line_macd_area_dict['end_price'] = line['end_price']
                line_macd_area_total_dict[abs(index)] = up_line_macd_area_dict
        index = index - 1
    return line_macd_area_total_dict


# 中枢只考虑最后一个暂时
def cal_trend_macd_area(code, cal_freq, date, new_5min_zs, new_5min_level_lines, upOrDown):
    macd_area_total_dict = {}
    if len(new_5min_zs) == 0:
        return macd_area_total_dict
    l2_last_zs = new_5min_zs[-1]
    zs_start_datets = str_to_date(l2_last_zs['start_time'])
    zs_end_datets = str_to_date(l2_last_zs['end_time'])
    l2_line_index = -1
    cal_l2_last_line = None
    cal_l2_last_line_index = None
    cal_pre_l2_last_line = None
    cal_pre_l2_last_line_index = None
    while True:
        if abs(l2_line_index) > len(new_5min_level_lines):
            break
        line = new_5min_level_lines[l2_line_index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_end_datets == zs_start_datets:
            if line['start_price'] < line['end_price']:
                cal_pre_l2_last_line = new_5min_level_lines[l2_line_index + 1]
                cal_pre_l2_last_line_index = l2_line_index + 1
                print('cal_pre_l2_last_line:' + str(cal_pre_l2_last_line))
            else:
                cal_pre_l2_last_line = line
                cal_pre_l2_last_line_index = l2_line_index
                print('cal_pre_l2_last_line:' + str(cal_pre_l2_last_line))
        if line_start_datets == zs_end_datets:
            cal_l2_last_line = line
            cal_l2_last_line_index = l2_line_index
            print('cal_l2_last_line:' + str(cal_l2_last_line))
        l2_line_index = l2_line_index - 1
    if cal_l2_last_line is not None and cal_pre_l2_last_line is not None:
        pre_macd_area, pre_last_macd_value = cal_macd_area(stock_code=code, line=cal_pre_l2_last_line,
                                                           cal_freq=cal_freq,
                                                           date=date)
        trend_macd_area_dict1 = {}
        trend_macd_area_dict1['macd_area'] = pre_macd_area
        trend_macd_area_dict1['start_time'] = cal_pre_l2_last_line['start_time']
        trend_macd_area_dict1['end_time'] = cal_pre_l2_last_line['end_time']
        trend_macd_area_dict1['start_price'] = cal_pre_l2_last_line['start_price']
        trend_macd_area_dict1['end_price'] = cal_pre_l2_last_line['end_price']
        macd_area_total_dict[abs(cal_pre_l2_last_line_index)] = trend_macd_area_dict1

        macd_area, last_macd_value = cal_macd_area(stock_code=code, line=cal_l2_last_line,
                                                   cal_freq=cal_freq,
                                                   date=date)
        trend_macd_area_dict2 = {}
        trend_macd_area_dict2['macd_area'] = macd_area
        trend_macd_area_dict2['start_time'] = cal_l2_last_line['start_time']
        trend_macd_area_dict2['end_time'] = cal_l2_last_line['end_time']
        trend_macd_area_dict2['start_price'] = cal_l2_last_line['start_price']
        trend_macd_area_dict2['end_price'] = cal_l2_last_line['end_price']

        macd_area_total_dict[abs(cal_l2_last_line_index)] = trend_macd_area_dict2
    return macd_area_total_dict


def find_trend_bc_line(code, cal_freq, date, new_5min_zs, new_5min_level_lines, upOrDown):
    line_macd_area_dict = cal_trend_macd_area(code=code, cal_freq=cal_freq,
                                              date=date, new_5min_zs=new_5min_zs,
                                              new_5min_level_lines=new_5min_level_lines, upOrDown=upOrDown)
    bc_line_index_list = []
    previous_key = None
    previous_value = None

    for key, value in line_macd_area_dict.items():
        if previous_key is not None:
            # 在这里进行对比
            print(f"前一个: key={previous_key}, value={previous_value}")
            print(f"当前的: key={key}, value={value}")
            if abs(previous_value['macd_area']) > 0 and value['macd_area'] / previous_value['macd_area'] < 1:
                dict = {}
                dict['bc_ld'] = value['macd_area'] / previous_value['macd_area']
                dict['current_line_index'] = key
                dict['prev_line_index'] = previous_key
                dict['current_line_macd_area_value'] = value
                dict['prev_line_macd_area_value'] = previous_value
                bc_line_index_list.append(dict)
        previous_key = key
        previous_value = value
    return bc_line_index_list


def analysis_lines25(freq_l1, l1_last_line, new_l2_lines):
    new_line_list = []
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
            # if abs(index) < len(new_l2_lines):
            #     pre_line = new_l2_lines[index - 1]
            #     pre_line_start_datets = str_to_date(pre_line['start_time'])
            #     pre_line_end_datets = str_to_date(pre_line['end_time'])
            #     if pre_line_start_datets < l1_line_start_datets:
            #         new_line_list.append(pre_line)
            #         break
        index = index - 1
    return new_line_list

def analysis_lines252(freq_l1, l1_last_line, new_l2_lines):
    new_line_list = []
    if freq_l1 == 'D':
        l1_line_start_datets = str_to_date3(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date3(l1_last_line['end_time'])
    else:
        l1_line_start_datets = str_to_date(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date(l1_last_line['end_time'])

    index = -1
    while True:
        if abs(index) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_end_datets <= l1_line_end_datets:
            new_line_list.append(line)
            # if abs(index) < len(new_l2_lines):
            #     pre_line = new_l2_lines[index - 1]
            #     pre_line_start_datets = str_to_date(pre_line['start_time'])
            #     pre_line_end_datets = str_to_date(pre_line['end_time'])
            #     if pre_line_start_datets < l1_line_start_datets:
            #         new_line_list.append(pre_line)
            #         break
        index = index - 1
    return new_line_list

def analysis_zs25(freq_l1, l1_last_line, new_l2_zss):
    new_zs_list = []
    l1_last_line_start_time = l1_last_line['start_time']
    l1_compare_date_ts = str_to_date(l1_last_line_start_time)
    zs_index = -1
    while True:
        if abs(zs_index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[zs_index])
        print('zs:', zs)
        # zs2 = eval(new_l2_zss[index-1])
        zs_start_datets = str_to_date(zs['start_time'])
        # zs2_start_datets = str_to_date(zs2['start_time'])
        if zs_start_datets > l1_compare_date_ts:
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
    return new_zs_list


def analysis_is_first_3buy(day_level_last_line, pro_a_l2, new_30min_level_lines):
    l1_last_line_start_time = day_level_last_line['start_time']
    l1_compare_date_ts = str_to_date(l1_last_line_start_time)
    zs_index = -1
    isFirst3Buy = False
    while True:
        if abs(zs_index) >= len(pro_a_l2):
            break

        zs = eval(pro_a_l2[zs_index])
        print('zs:', zs)
        zs_start_datets = str_to_date(zs['start_time'])
        zs_end_datets = str_to_date(zs['end_time'])
        if zs_end_datets >= l1_compare_date_ts >= zs_start_datets:
            isFirst3Buy = True
            # break
        break
        # zs_index = zs_index - 1
    return isFirst3Buy


def cal_signals(code, date, pre_trade_date):
    macdNearZero = False
    macdNearZero2 = False
    tsds = TSDataSource()
    near_zero_days, near_zero_dates, day2, dates2, gold_cross = calculate_dif_dea_near_zero_with_dates(stock_code=code,
                                                                                                       date=date)
    print('stock:', code, 'near_zero_dates:', near_zero_dates, 'pre_trade_date:', pre_trade_date)
    if len(near_zero_dates) > 0 and near_zero_dates[-1] == pre_trade_date:
        macdNearZero = True

    if len(dates2) > 0 and dates2[-1] == pre_trade_date:
        macdNearZero2 = True
    return macdNearZero2, macdNearZero, gold_cross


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


def filter_new_zs_date(date, pre_trade_date):
    filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy3', pre_trade_date)
    for i in range(1, 9):
        un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
                                                                  '', 'buy3', pre_trade_date)
        if un_filter_stock_count == 0:
            break

    # filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy2', pre_trade_date)
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
    #                                                               '', 'buy2', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break
    #
    # filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy1', pre_trade_date)
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
    #                                                               '', 'buy1', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break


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
    t_a = get_universe_day_stock_list2(date=date)
    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code)
        f.write('\n')
    f.close()


def generate_hx_day_stock_c1_list(date):
    t_a = get_universe_day_stock_list2c1(date=date)
    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_c1_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code)
        f.write('\n')
    f.close()


def generate_hx_day_stock_c2_list(date):
    t_a = get_universe_day_stock_list2c2(date=date)
    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_c2_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code)
        f.write('\n')
    f.close()


def generate_hx_day_stock_list_buy3(date):
    t_a = get_universe_day_stock_list2buy3(date=date)
    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_buy3_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code)
        f.write('\n')
    f.close()


def generate_hx_day_stock_list_checkbuy(date,type):
    t_a = get_universe_day_stock_checkbuy(date=date,type=type)
    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_checkbuy+'+type+'_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code)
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
        stock_arr = get_universe_day_stock_list2(date=date)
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


def filter_week_stocks_rise(date):
    tsds = TSDataSource()
    es_hy = ESHangYe()
    if True:
        stock_arr = get_universe_day_stock_list2(date=date)
        codePriceDict = {}
        for s in stock_arr:
            code = s.code
            start_price = tsds.getStockPrice(code=code, startDate=tsds.getStartByEdate2(date, 1920), endDate=date)
            end_price = es_hy.getCurrentPrice(code=code)
            print('code:', code, 'start_price:', start_price, 'end_price:', end_price)
            r = (float(end_price) / float(start_price) - 1) * 100
            print('code:', code, 'rise:', r)
            codePriceDict[code] = r
        sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)


def filter_past_week_stock_rise(week_start, week_end):
    tsds = TSDataSource()
    es_hy = ESHangYe()
    if True:
        stock_arr = get_universe_day_stock_list2(date=week_start)
        codePriceDict = {}
        for s in stock_arr:
            code = s.code
            start_price = tsds.getStockOpenPrice(code=code, startDate=tsds.getStartByEdate2(week_start, 1920),
                                                 endDate=week_start)
            end_price = tsds.getStockPrice(code=code, startDate=tsds.getStartByEdate2(week_end, 1920), endDate=week_end)
            print('code:', code, 'start_price:', start_price, 'end_price:', end_price)
            r = (float(end_price) / float(start_price) - 1) * 100
            print('code:', code, 'rise:', r)
            codePriceDict[code] = r
        sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)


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


# 603041 002373 603130  #603185 #603130
# 002827 600731 600537 002430 603028 002096 000421
# 000899 001269

# 600537  002827 002430 603028 002096  000899

# 000037

if __name__ == "__main__":
    # filter_past_week_stock_rise('20250630','20250706')
    # filter_week_stocks_rise('20250721')
    # generate_hx_day_stock_c1_list('20251103')
    # generate_hx_day_stock_c2_list('20251103')
    # generate_hx_day_stock_list_buy3('20251110')
    # generate_hx_day_stock_list('20251201')
    # generate_hx_day_stock_list_checkbuy(date='20251222',type='trend_buy2')
    tsds = TSDataSource()
    dateArr = ['20251222']
    for date in dateArr:
        send_qq_mail('Filter new zs', 'date:' + date  + 'start')
        pre_trade_date = tsds.getPreTradeDate(date)
        filter_new_zs_date(date, tsds.formatDateDB(pre_trade_date))
        send_qq_mail('Filter new zs', 'date:' + date + 'end')

    # analysis_zss(code='001389.SZ',date='20251009',freq_l1='30min',pre_trade_date='20250930')
    # analysis_zss(code='601116.SH', date='20251010', freq_l1='30min', pre_trade_date='20251009')
    # analysis_zss(code='002328.SZ', date='20251014', freq_l1='30min', pre_trade_date='20251013')
