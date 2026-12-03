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
from db.basic.TwoLevelUniverseModel26 import create_stock_universe_item
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list3
from db.basic.TwoLevelUniverseModel26 import remove_universe_stock
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list2
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list26
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list27
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list62
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_up_zs_zg

from py_ts_macd_area3 import cal_macd_area
from py_ts_macd_area3 import cal_dif_cross_zero_times

from ts_hx_finder_c1_cdb2 import *
from YQQJTMacd import find_macd_golden_cross
from YQQJTMacd import is_code_macd_golden_cross
from db.basic.DayRecordModel import get_day_record2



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

def cook_day_buy3_cursor(cursor,date,freq,type):
    code_arr = []
    dict_arr = []
    for c in cursor:
        code_arr.append(c)
        dict = {}
        dict['code'] = c
        dict['date'] = date
        dict['freq'] = freq
        dict['type'] = type
        dict_arr.append(dict)
    print(dict_arr)
    return dict_arr

def cook_macd_cursor(cursor,date,freq,type):
    code_arr = []
    dict_arr = []
    for c in cursor:
        code_arr.append(c['code'])
        dict = {}
        dict['code'] = c['code']
        dict['date'] = date
        dict['freq'] = freq
        dict['type'] = type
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
    if type_l1 == 'day_buy3':
        stock_l1_cursor = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1, freq=freq_l1)
        stock_l1_dict = cook_cursor(stock_l1_cursor)
        if len(stock_l1_dict) == 0:
            day_buy3_stocks = tsds.filterAllStocks()
            stock_l1_dict = cook_day_buy3_cursor(day_buy3_stocks, date, freq_l1, type_l1)
        else:
            stock_l1_cursor = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1, freq=freq_l1)
            stock_l1_dict = cook_cursor(stock_l1_cursor)
    elif type_l1 == 'macd_gold':
        macd_stocks = find_macd_golden_cross(date=date)
        stock_l1_dict = cook_macd_cursor(macd_stocks,date,freq_l1,type_l1)
    elif type_l1 == 'real':
        stock_l1_cursor = get_universe_day_stock_up_zs_zg(date=date)
        stock_l1_dict = cook_cursor(stock_l1_cursor)
    else:
        stock_l1_cursor = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1, freq=freq_l1)
        stock_l1_dict = cook_cursor(stock_l1_cursor)

    random.shuffle(stock_l1_dict)
    t_count = 20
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
    stock_list = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1, freq=freq_l1)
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
        # if code != '605488.SH':
        #     continue
        try:

            code, date, freq_l1_re,type_l1_re, downLineSize, downZSSize, lastDownZS, lastDownZSZG, upLineSize, upZSSize, firstUpZS, firstUpZSZD, closePrice, closeDate,trend,upRise,oneMinuteSignal,fiveMinuteSignal,startPrice,lastZS,isEnterZSLineGG,lastL2LineTrend,checkBuySignal,lastZSSize,lastL2Line = analysis_zss(
                code=code, date=date, freq_l1=freq_l1, type_l1=type_l1,pre_trade_date=pre_trade_date)
            remove_universe_stock(code=str(code), date=str(date), freq=str(freq_l1_re),
                                  type=str(type_l1_re))
            create_stock_universe_item(code=str(code), date=str(date), type=str(type_l1_re), freq=str(freq_l1_re),downLineSize=str(downLineSize),downZSSize=str(downZSSize),
                                       lastDownZS=str(lastDownZS),lastDownZSZG=str(lastDownZSZG),upLineSize=str(upLineSize),upZSSize=str(upZSSize),firstUpZS=str(firstUpZS),
                                       firstUpZSZD=str(firstUpZSZD),closePrice=str(closePrice),closeDate=str(closeDate),trend=str(trend),upRise=str(upRise),oneMinuteSignal=str(oneMinuteSignal),fiveMinuteSignal=str(fiveMinuteSignal),startPrice=str(startPrice),lastZS=str(lastZS),isEnterZSLineGG=str(isEnterZSLineGG),lastL2LineTrend=str(lastL2LineTrend),checkBuySignal=str(checkBuySignal),lastZSSize=str(lastZSSize)
                                       )
        except Exception as e:
            traceback.print_exc()
            continue

def analysis_pre_zss(code, date):
    d_up_line_start_date = ''
    d_up_zs_start_date = ''
    upRise = ''
    tsds = TSDataSource()
    df2 = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 1920 * 2 * 2 * 2), date,
                                'D', 1)
    dft = df2
    print('Start make fenxing')
    fx_df = make_fenxing(code=code, date=date, dft=dft, freq='D')
    print('end make fenxing')
    fx_df_0 = fx_df.copy()
    df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq='D', level=0, lines=[])
    d_last_line = lines[-1]
    last_pro = None
    if len(pro_a) > 0:
        last_pro = eval(pro_a[-1])
    if last_pro is not None:
        # 突破中枢上涨
        d_last_line = lines[-1]
        d_last_line2 = lines[-2]
        d_last_line3 = lines[-3]
        d_last_line4 = lines[-4]
        last_zs_zg = float(last_pro['zg'])
        if str_to_date3(d_last_line['start_time']) == str_to_date3(last_pro['end_time']):
            con1 = d_last_line['start_price'] < d_last_line['end_price']
            con2 = d_last_line['end_price'] > last_zs_zg
            if con1 and con2:
                d_up_line_start_date = lines[-1]['start_time']
                d_up_zs_start_date = lines[-1]['start_time']
                upRise = str(d_last_line['end_price'] / d_last_line['start_price'])
        elif str_to_date3(d_last_line2['start_time']) == str_to_date3(last_pro['end_time']):
            con1 = d_last_line['start_price'] > d_last_line['end_price']
            con2 = d_last_line['end_price'] > last_zs_zg
            con3 = d_last_line2['end_price'] > last_zs_zg
            if con1 and con2 and con3:
                d_up_line_start_date = lines[-2]['start_time']
                d_up_zs_start_date = lines[-2]['start_time']
                upRise = str(d_last_line2['end_price'] / d_last_line2['start_price'])
        elif str_to_date3(d_last_line3['start_time']) == str_to_date3(last_pro['end_time']):
            con1 = d_last_line['start_price'] < d_last_line['end_price']
            con2 = d_last_line['end_price'] > last_zs_zg
            con3 = d_last_line2['end_price'] > last_zs_zg
            con4 = d_last_line3['start_price'] < d_last_line3['end_price']
            con5 = d_last_line3['end_price'] > last_zs_zg
            if con1 and con2 and con3 and con4 and con5:
                d_up_line_start_date = lines[-3]['start_time']
                d_up_zs_start_date = lines[-3]['start_time']
                upRise = str(d_last_line['end_price'] / d_last_line['start_price'])
        elif str_to_date3(d_last_line4['start_time']) == str_to_date3(last_pro['end_time']):
            con1 = d_last_line['start_price'] > d_last_line['end_price']
            con2 = d_last_line['end_price'] > last_zs_zg
            con3 = d_last_line2['end_price'] > last_zs_zg
            con4 = d_last_line3['start_price'] > d_last_line3['end_price']
            con5 = d_last_line3['end_price'] > last_zs_zg
            con6 = d_last_line['start_price'] < d_last_line['end_price']
            con7 = d_last_line['end_price'] > last_zs_zg
            if con1 and con2 and con3 and con4 and con5 and con6 and con7:
                d_up_line_start_date = lines[-4]['start_time']
                d_up_zs_start_date = lines[-4]['start_time']
                upRise = str(d_last_line['end_price'] / d_last_line['start_price'])
    return d_up_line_start_date,d_up_zs_start_date,upRise

def analysis_zss(code, date, freq_l1,type_l1, pre_trade_date):

    downLineSize = ''
    downZSSize = ''
    lastDownZS = ''
    lastDownZSZG = ''

    upLineSize = ''
    upZSSize = ''
    firstUpZS = ''
    firstUpZSZD = ''
    closePrice = ''
    closeDate = ''
    trend = ''
    upRise = ''
    oneMinuteSignal = ''
    fiveMinuteSignal = ''
    startPrice = ''
    lastZS = ''
    isEnterZSLineGG = ''
    lastL2LineTrend = ''
    onMinFirstUpZS = ''
    check_buy_signal = ''
    lastZSSize = ''
    lastL2Line =''
    d_up_line_start_date,d_up_zs_start_date,upRise1 = analysis_pre_zss(code=code,date=date)
    print('d_up_line_start_date:',d_up_line_start_date)
    if d_up_line_start_date != '':
        upRise = upRise1
        tsds = TSDataSource()
        eshy = ESHangYe()
        df2 = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 1920 * 2 * 2 * 2), date,
                                    '1min', 12)
        # dft = dft.dropna().reset_index()
        freq = '1min'
        if type_l1 == 'real':
            df1 = eshy.get_code_k_line(code, freq)
            dft = pd.concat([df2, df1], ignore_index=True)
        else:
            dft  = df2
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
        # if len(pro_a_l2) <= 2:
        #     df2 = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 250 * 9), date,
        #                                 '1min', 12)
        #     # dft = dft.dropna().reset_index()
        #     freq = '1min'
        #     if type_l1 == 'real':
        #         df1 = eshy.get_code_k_line(code, freq)
        #         dft = pd.concat([df2, df1], ignore_index=True)
        #     else:
        #         dft = df2
        #     print('Start make fenxing')
        #     fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
        #     print('end make fenxing')
        #     fx_df_0 = fx_df.copy()
        #     fx_df_1 = fx_df.copy()
        #     fx_df_2 = fx_df.copy()
        #     fx_df_3 = fx_df.copy()
        #     df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0,
        #                                                       lines=[])
        #     df1_l1, lines_l1, pro_a_l1, trails_l1, buy_list_l1 = c1_buy_sell(code=code, date=date, dft=fx_df_1,
        #                                                                      freq=freq,
        #                                                                      level=1,
        #                                                                      lines=lines)
        #     df1_l2, lines_l2, pro_a_l2, trails_l2, buy_list_l2 = c1_buy_sell(code=code, date=date, dft=fx_df_2,
        #                                                                      freq=freq,
        #                                                                      level=2,
        #                                                                      lines=lines_l1)
        if len(pro_a_l2) >= 2:
            l1_line_start_datets = str_to_date3(d_up_line_start_date)
            last_zs = eval(pro_a_l2[-1])
            pre_last_zs = eval(pro_a_l2[-2])
            upRise = float(last_zs['gg']) / float(pre_last_zs['gg'])
            con1 = float(last_zs['zg']) > float(pre_last_zs['zg']) and float(last_zs['zd']) > float(pre_last_zs['zd'])
            con2 = str_to_date(last_zs['start_time']) > l1_line_start_datets
            con3 = str_to_date(pre_last_zs['start_time']) < l1_line_start_datets
            if con1 and con2 and con3:
                lastZS = last_zs
                lastZSSize = '1'
                l2_line_index = - 1
                target_enter_zs_line_l2 = None
                while True:
                    if abs(l2_line_index) > len(lines_l2):
                        break
                    enter_zs_line_l2 = lines_l2[l2_line_index]
                    if str_to_date(enter_zs_line_l2['end_time']) == str_to_date(last_zs['start_time']):
                        target_enter_zs_line_l2 = enter_zs_line_l2
                        break
                    l2_line_index = l2_line_index - 1
                if  target_enter_zs_line_l2:
                    if target_enter_zs_line_l2['start_price'] < target_enter_zs_line_l2['end_price']:
                        upRise = target_enter_zs_line_l2['end_price'] / target_enter_zs_line_l2['start_price']
                        if target_enter_zs_line_l2['end_price'] == float(last_zs['gg']):
                            print('enter_zs_line_l2:',str(target_enter_zs_line_l2))
                            isEnterZSLineGG = '1'
                        if target_enter_zs_line_l2['end_price'] == float(last_zs['zg']):
                            print('enter_zs_line_l2:', str(target_enter_zs_line_l2))
                            diffRise =  float(last_zs['gg']) / float(last_zs['zg'])
                            if diffRise < 1.16:
                                isEnterZSLineGG = '2'
                check_buy_signal = ''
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
                l30min_level_last_line = lines_l2[-1]
                if  cal_is_leave_zs_zg_line(last_zs,l30min_level_last_line):
                    new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
                    if len(new_5min_level_lines) <= 3:
                        if l30min_level_last_line['end_price'] > float(last_zs['zg']):
                            fiveMinuteSignal = 'up_p_zs_zg'
                    elif len(new_5min_level_lines) > 3:
                        # 同级别重构中枢
                        new_5min_level_lines_re = restore_lines(new_5min_level_lines[::-1])
                        re_generate_new_5min_zs_arr, tails = get_pivot(new_5min_level_lines_re)
                        five_min_sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr, fx_df_3)
                        if cal_up_trend_zs_size(five_min_sub_zs_arr,
                                                str_to_date(l30min_level_last_line['start_time'])) == 1:
                            # pro_a_5min = process_pivot(re_generate_new_5min_zs_arr)
                            last_5min_zs = eval(five_min_sub_zs_arr[-1])
                            firstUpZS = last_5min_zs
                            signal, interval = buy_point1(re_generate_new_5min_zs_arr, tails)
                            if signal:
                                fiveMinuteSignal = 'buy1'
                            signal, interval = buy_point2_2(re_generate_new_5min_zs_arr, tails)
                            if signal:
                                fiveMinuteSignal = 'buy2'
                            signal, interval = buy_point3_des(re_generate_new_5min_zs_arr, tails)
                            if signal:
                                fiveMinuteSignal = 'buy3'
                            signal, interval = buy_point23(re_generate_new_5min_zs_arr, tails)
                            if signal:
                                fiveMinuteSignal = 'buy3'
                            print('fiveMinuteSignal:', fiveMinuteSignal)
                        else:
                            new_1min_level_lines = analysis_lines25('1min', l30min_level_last_line, lines)
                            if len(new_1min_level_lines) >= 1:
                                # 同级别重构中枢
                                new_1min_level_lines_re = restore_lines(new_1min_level_lines[::-1])
                                re_generate_new_1min_zs_arr, tails = get_pivot(new_1min_level_lines_re)
                                # pro_a_1min = process_pivot(re_generate_new_1min_zs_arr)
                                one_min_sub_zs_arr = zs_arr_str(re_generate_new_1min_zs_arr, fx_df_3)
                                if cal_up_trend_zs_size(one_min_sub_zs_arr,
                                                        str_to_date(l30min_level_last_line['start_time'])) == 1:
                                    last_1min_zs = eval(one_min_sub_zs_arr[-1])
                                    lastDownZS = last_1min_zs
                                    signal, interval = buy_point1(re_generate_new_1min_zs_arr, tails)
                                    if signal:
                                        oneMinuteSignal = 'buy1'
                                    signal, interval = buy_point2_2(re_generate_new_1min_zs_arr, tails)
                                    if signal:
                                        oneMinuteSignal = 'buy2'
                                    signal, interval = buy_point3_des(re_generate_new_1min_zs_arr, tails)
                                    if signal:
                                        oneMinuteSignal = 'buy3'
                                    signal, interval = buy_point23(re_generate_new_1min_zs_arr, tails)
                                    if signal:
                                        oneMinuteSignal = 'buy3'
                                    print('oneMinuteSignal:', oneMinuteSignal)
    return code,date,freq_l1,type_l1,downLineSize,downZSSize,lastDownZS,lastDownZSZG,upLineSize,upZSSize,firstUpZS,firstUpZSZD,closePrice,closeDate,trend,upRise,oneMinuteSignal,fiveMinuteSignal,startPrice,lastZS,isEnterZSLineGG,lastL2LineTrend,check_buy_signal,lastZSSize,lastL2Line

def cal_up_trend_zs_size(sub_zs_arr,l1_line_start_datets):
    index = -1
    up_trend_num = 0
    while True:
        if abs(index) > len(sub_zs_arr):
            break
        zs = eval(sub_zs_arr[index])
        if str_to_date(zs['start_time']) > l1_line_start_datets:
            up_trend_num += 1
        index = index - 1
    return up_trend_num

def cal_is_leave_zs_zg_line(zs,line):
    con1 = str_to_date(zs['end_time']) == str_to_date(line['start_time'])
    con2 = line['start_price'] < line['end_price']
    con3 = line['end_price'] > float(zs['zg'])
    return con1 and con2 and con3

def cal_pre_date_l2_sub_zs_arr(code,date):
    tsds = TSDataSource()
    dft = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2), date,
                                 '1min', 6)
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
    l30min_level_last_line = lines_l2[-1]
    if l30min_level_last_line['start_price'] < l30min_level_last_line['end_price']:
        l30min_level_last_line = lines_l2[-2]
    new_5min_level_lines = analysis_lines25('5min', l30min_level_last_line, lines_l1)
    new_5min_level_lines_re = restore_lines(new_5min_level_lines[::-1])
    re_generate_new_5min_zs_arr, a = get_pivot(new_5min_level_lines_re)
    sub_zs_arr = zs_arr_str(re_generate_new_5min_zs_arr, fx_df_3)
    return sub_zs_arr,new_5min_level_lines

def convert_datetime_format(time_str):
    """
    '%Y-%m-%d %H:%M:%S' -> '%Y%m%d'
    """
    dt = datetime.datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
    return dt.strftime("%Y%m%d")

def filter_up_zs_zg_stocks_by_date(date,type,zsSzie):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list27(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        time.sleep(0.2)
        code = stock.code
        if not stock.lastZS:
            continue
        # if code != '603520.SH':
        #     continue

        if stock.lastZS == '':
            continue
        # lastZSSize = int(stock.lastZSSize)
        # if lastZSSize != zsSzie:
        #     continue
        lastZS1 = eval(stock.lastZS)
        lastZSZG = float(lastZS1['zg'])
        if lastZSZG == '':
            continue
        zg = float(lastZSZG)
        df = tsds.getStockInfoFreq(code=code,startDate=tsds.getStartByEdate2(date),endDate=date,freq='D')
        currentClosePrice = df['close'].values[-1]
        preClosePrice  = df['close'].values[-2]
        print('code:',code,'lastZSZG:',lastZSZG,'currentClosePrice:',currentClosePrice)
        con1 = True
        con2 = float(currentClosePrice) >= zg and preClosePrice < zg
        con3 = stock.trend == 'UP'
        con4 = currentClosePrice >= preClosePrice * 1.03
        if con1 and con2 :
            upZGStocks.append(code)
            if stock.upRise != '':
                if stock.upRise is None:
                    codePriceDict[code] = 1.0
                else:
                    codePriceDict[code] = float(stock.upRise)
            else:
                codePriceDict[code] = 1.0

    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())
def filter_up_zs_zg_stocks_by_date2(date,type):
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list2(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        isEnterZSLineGG = stock.isEnterZSLineGG
        # if isEnterZSLineGG != '1':
        #     continue
        if not stock.lastZS:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        if True:
            codePriceDict[code] = 1.0
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())


def filter_up_zs_zg_stocks_by_date333(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        if stock.isEnterZSLineGG != '1':
            continue
        if True:
            codePriceDict[code] = '1.0'
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())

def filter_up_zs_zg_stocks_by_date222(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        if stock.isEnterZSLineGG != '2':
            continue
        if True:
            codePriceDict[code] = '1.0'
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())

def filter_up_zs_zg_stocks_by_date33(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        if not stock.firstUpZS:
            continue
        if not stock.lastZS:
            continue
        if stock.lastZS == '':
            continue
        if is_code_macd_golden_cross(code=code,date=date):
            codePriceDict[code] = '1.0'
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())

def filter_up_zs_zg_stocks_by_date3(date,type,isEnterZSLineGG1):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code

        if not stock.lastZS:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        isEnterZSLineGG = stock.isEnterZSLineGG

        if isEnterZSLineGG == isEnterZSLineGG1:
            df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(date), endDate=date, freq='D')
            currentClosePrice = df['close'].values[-1]
            preClosePrice  = df['close'].values[-2]
            lastZS1Zg = float(lastZS1['zg'])
            print('stock current close price:',currentClosePrice,'lastZS1Zg:',lastZS1Zg)

            if currentClosePrice >= lastZS1Zg > preClosePrice:
                codePriceDict[code] = 1.0
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())


def is_stock_up_zg_and_huichou_bupo(date,code,lastZS1,isReal):
    tsds = TSDataSource()
    eshy = ESHangYe()
    last_zs_end_time_ts = str_to_date(lastZS1['end_time'])
    last_zs_zg = float(lastZS1['zg'])
    dft = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2), date,
                                '1min', 1)
    if isReal:
        df1 = eshy.get_code_k_line(code, '1min')
        dft = pd.concat([dft, df1], ignore_index=True)
        print('dft:', dft)
    # dft = dft.dropna().reset_index()
    freq = '1min'
    print('Start make fenxing')
    fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
    print('end make fenxing')
    fx_df_0 = fx_df.copy()
    fx_df_1 = fx_df.copy()
    df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0,
                                                      lines=[])
    # 1 中枢后新生成的line
    new_1min_lines = []
    new_1min_line_index = -1
    while True:
        if abs(new_1min_line_index) > len(lines):
            break
        new_1min_line = lines[new_1min_line_index]
        if str_to_date(new_1min_line['start_time']) >= last_zs_end_time_ts:
            new_1min_lines.append(new_1min_line)
        new_1min_line_index = new_1min_line_index - 1
    print('new_1min_lines:', new_1min_lines)
    new_1min_lines = new_1min_lines[::-1]
    print('RE_new_1min_lines:', new_1min_lines)
    if len(new_1min_lines) < 3:
        return False
    # 2 找出突破中枢
    new_1_min_up_zs_zg_line_index = - 2
    new_1_min_up_zs_zg_line_found_index = -1
    while True:
        if abs(new_1_min_up_zs_zg_line_index -1) > len(new_1min_lines):
            break
        new_1min_up_zg_zg_pre_line = new_1min_lines[new_1_min_up_zs_zg_line_index-1]
        new_1min_up_zg_zg_line = new_1min_lines[new_1_min_up_zs_zg_line_index]
        new_1min_up_zg_zg_next_line = new_1min_lines[new_1_min_up_zs_zg_line_index+1]
        con1 = new_1min_up_zg_zg_line['start_price'] < new_1min_up_zg_zg_line['end_price']
        con2 = new_1min_up_zg_zg_line['end_price'] > last_zs_zg
        con3 = new_1min_up_zg_zg_next_line['start_price'] > new_1min_up_zg_zg_next_line['end_price']
        con4 = new_1min_up_zg_zg_next_line['end_price'] > last_zs_zg
        con5 = new_1min_up_zg_zg_pre_line['end_price'] < last_zs_zg
        if con1 and con2 and con3 and con4 and con5:
            new_1_min_up_zs_zg_line_found_index = new_1_min_up_zs_zg_line_index
            break
        new_1_min_up_zs_zg_line_index = new_1_min_up_zs_zg_line_index - 1
    if new_1_min_up_zs_zg_line_found_index != -1:
        new_1_min_up_zs_zg_line = new_1min_lines[new_1_min_up_zs_zg_line_found_index]
        print('FOUND UP ZS ZG LINE:', new_1_min_up_zs_zg_line)
        # 3 突破后回抽不破
        print('len new 1min lines:', len(new_1min_lines), 'zs up zg index:', new_1_min_up_zs_zg_line_found_index)
        if len(new_1min_lines) - abs(new_1_min_up_zs_zg_line_found_index) + 2 < len(new_1min_lines):
            check_after_line_index = -1
            isAllLineAboveZG = True
            while True:
                if check_after_line_index == new_1_min_up_zs_zg_line_found_index:
                    break
                check_1min_line = new_1min_lines[check_after_line_index]
                if check_1min_line['end_price'] < last_zs_zg:
                    isAllLineAboveZG = False
                    break
                check_after_line_index = check_after_line_index - 1
            return isAllLineAboveZG
    return False

def filter_up_zs_zg_and_huichou_bupo_stocks_by_date3_real(date,type,isEnterZSLineGG1):
    tsds = TSDataSource()
    pre_trade_date = tsds.getPreTradeDate(date)
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}
    for stock in stocks_cursor:
        code = stock.code
        # if code != '002803.SZ':
        #     continue
        if not stock.lastZS:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        isEnterZSLineGG = stock.isEnterZSLineGG

        if isEnterZSLineGG == isEnterZSLineGG1:
            if is_stock_up_zg_and_huichou_bupo(date=date,code=code,lastZS1=lastZS1,isReal=True):
                if not is_stock_up_zg_and_huichou_bupo(date=date, code=code, lastZS1=lastZS1,isReal=False):
                    codePriceDict[code] = '1.0'
                    send_qq_mail('TODAY BUY:','code:'+code+',isEnterZSLineGG1:'+isEnterZSLineGG1)
    print('codePriceDict:',codePriceDict)
    return codePriceDict
def filter_up_zs_zg_and_huichou_bupo_stocks_by_date3(date,type,isEnterZSLineGG1):
    tsds = TSDataSource()
    pre_trade_date = tsds.getPreTradeDate(date)
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}
    for stock in stocks_cursor:
        code = stock.code
        # if code != '000066.SZ':
        #     continue
        if not stock.lastZS:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        isEnterZSLineGG = stock.isEnterZSLineGG

        if isEnterZSLineGG == isEnterZSLineGG1:
            if is_stock_up_zg_and_huichou_bupo(date=date,code=code,lastZS1=lastZS1,isReal=False):
                if not is_stock_up_zg_and_huichou_bupo(date=pre_trade_date, code=code, lastZS1=lastZS1,isReal=False):
                    codePriceDict[code] = '1.0'
                    send_qq_mail('TODAY BUY:','cdoe'+code+'date:'+date+'isEnterZSLineGG1:'+isEnterZSLineGG1)
    print('codePriceDict:',codePriceDict)
    return codePriceDict

def filter_up_zs_zg_stocks_by_date31(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list62(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code

        if not stock.firstUpZS:
            continue
        if stock.firstUpZS == '':
            continue
        lastZS1 = eval(stock.firstUpZS)
        isEnterZSLineGG = stock.isEnterZSLineGG

        if isEnterZSLineGG == '1':
            df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(date), endDate=date, freq='D')
            currentClosePrice = df['close'].values[-1]
            preClosePrice  = df['close'].values[-2]
            lastZS1Zg = float(lastZS1['zg'])
            print('stock current close price:',currentClosePrice,'lastZS1Zg:',lastZS1Zg)

            if currentClosePrice >= lastZS1Zg > preClosePrice:
                codePriceDict[code] = 1.0
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())
def filter_up_zs_zg_stocks_by_date5(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list2(date='20260521',type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        if not stock.lastZS:
            continue
        if not stock.lastZSSize:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        lastZS1Num = int(lastZS1['size'])
        lastZSSize = int(stock.lastZSSize)
        firstUpZS = stock.firstUpZS
        isEnterZSLineGG = stock.isEnterZSLineGG
        checkBuySignal = stock.checkBuySignal
        try:
            if lastZSSize == 1 or lastZSSize == 2:
                dft = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2), date,
                                            '1min', 1)
                dft = dft.dropna().reset_index()
                freq = '1min'
                print('Start make fenxing')
                fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
                print('end make fenxing')
                fx_df_0 = fx_df.copy()
                fx_df_1 = fx_df.copy()
                df1, lines, pro_a, trails, buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0,
                                                                  lines=[])
                df1_l1, lines_l1, pro_a_l1, trails_l1, buy_list_l1 = c1_buy_sell(code=code, date=date, dft=fx_df_1,
                                                                                 freq=freq,
                                                                                 level=1,
                                                                                 lines=lines)
                # 5min 突破zs zg 回抽不破zg
                n_last_5min_line = lines_l1[-1]
                n_pre_last_5min_line = lines_l1[-2]
                new_1min_lines = analysis_lines25e('5min', lines_l1[-1], lines)
                if len(new_1min_lines) < 3:
                    n_last_5min_line = lines_l1[-2]
                    n_pre_last_5min_line = lines_l1[-3]
                    new_1min_lines = analysis_lines25e('5min', lines_l1[-2], lines)
                n_last_zs = lastZS1
                con1 = n_pre_last_5min_line['start_price'] < float(n_last_zs['zg'])
                con2 = n_pre_last_5min_line['end_price'] > float(n_last_zs['zg'])
                con3 = n_pre_last_5min_line['start_price'] < n_pre_last_5min_line['end_price']
                con4 = n_last_5min_line['start_price'] > n_last_5min_line['end_price']
                con5 = len(new_1min_lines) >= 3
                con6 = n_last_5min_line['end_price'] > float(n_last_zs['zg'])
                if con1 and con2 and con3 and con4 and con5 and con6:
                    fiveMinuteSignal = 'T30Buy'
                    codePriceDict[code] = 1.0
                    print(' zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz   fiveMinuteSignal:', fiveMinuteSignal)
                    send_qq_mail('T30Buy','code:'+code)
                # codePriceDict[code] = 1.0
                # df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(date), endDate=date, freq='D')
                # currentClosePrice = df['close'].values[-1]
                # preClosePrice  = df['close'].values[-2]
                # lastZS1Zg = float(lastZS1['zg'])
                # print('stock current close price:',currentClosePrice,'lastZS1Zg:',lastZS1Zg)
                #
                # if currentClosePrice >= float(lastZS1['zg']) > preClosePrice:
                #     codePriceDict[code] = 1.0
        except Exception as e:
            print(e)
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())

def filter_up_zs_zg_stocks_by_date4(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list2(date='20260518',type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        if not stock.lastZS:
            continue
        if not stock.lastZSSize:
            continue
        if stock.lastZS == '':
            continue
        lastZS1 = eval(stock.lastZS)
        lastZS1Num = int(lastZS1['size'])
        lastZSSize = int(stock.lastZSSize)
        firstUpZS = stock.firstUpZS
        isEnterZSLineGG = stock.isEnterZSLineGG
        checkBuySignal = stock.checkBuySignal

        if checkBuySignal == 'buy3':
            codePriceDict[code] = 1.0
            # df = tsds.getStockInfoFreq(code=code, startDate=tsds.getStartByEdate2(date), endDate=date, freq='D')
            # currentClosePrice = df['close'].values[-1]
            # preClosePrice  = df['close'].values[-2]
            # lastZS1Zg = float(lastZS1['zg'])
            # print('stock current close price:',currentClosePrice,'lastZS1Zg:',lastZS1Zg)
            #
            # if currentClosePrice >= float(lastZS1['zg']) > preClosePrice:
            #     codePriceDict[code] = 1.0
    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
    return list(codePriceDict.keys())

def filter_up_zs_zg_macd_stocks_by_date(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list2(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        firstUpZS = stock.firstUpZS
        # if firstUpZS == '':
        #     continue
        # zg = float(downZSZG)
        # downZSSize = float(stock.downZSSize)
        # df = tsds.getStockInfoFreq(code=code,startDate=tsds.getStartByEdate2(date),endDate=date,freq='D')
        # currentClosePrice = df['close'].values[-1]
        # preClosePrice  = df['close'].values[-2]
        # con1 = downZSSize >=1
        # con2 = currentClosePrice >= zg and preClosePrice < zg
        # con3 = stock.trend == 'UP'
        # con4 = currentClosePrice >= preClosePrice * 1.09
        if True:
            # upZGStocks.append(code)
            if  is_code_macd_golden_cross(code=code,date=date):
                if stock.upRise is  None or stock.upRise == '':
                    stock.upRise = '1.0'
                codePriceDict[code] = float(stock.upRise)

    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)

def filter_up_two_zs_zg_stocks_by_date(date,type):
    tsds = TSDataSource()
    upZGStocks = []
    stocks_cursor = get_universe_day_stock_list2(date=date,type=type)
    codePriceDict = {}

    for stock in stocks_cursor:
        code = stock.code
        downZSZG = stock.lastDownZSZG
        if downZSZG == '':
            continue
        zg = float(downZSZG)
        downZSSize = float(stock.downZSSize)
        df = tsds.getStockInfoFreq(code=code,startDate=tsds.getStartByEdate2(date),endDate=date,freq='D')
        currentClosePrice = df['close'].values[-1]
        preClosePrice  = df['close'].values[-2]
        con1 = downZSSize >=2
        con2 = currentClosePrice >= zg and preClosePrice < zg
        con3 = stock.trend == 'UP'
        con4 = currentClosePrice >= preClosePrice * 1.09
        if con1 and con2:
            # upZGStocks.append(code)
            if stock.upRise != '':
                if stock.upRise is None:
                    codePriceDict[code] = 1.0
                else:
                    codePriceDict[code] = float(stock.upRise)

    sort_lists = sorted(codePriceDict.items(), key=lambda e: e[1], reverse=True)
    print('sort_lists:', sort_lists)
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
        if abs(index-1) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if line_start_datets >= l1_line_start_datets:
            new_line_list.append(line)
            # if line_start_datets == l1_line_start_datets:
            #     pre_line = new_l2_lines[index - 1]
            #     new_line_list.append(pre_line)

        index = index - 1
    return new_line_list


def analysis_lines25e(freq_l1, l1_last_line, new_l2_lines):
    new_line_list = []
    if freq_l1 == 'D':
        l1_line_start_datets = str_to_date3(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date3(l1_last_line['end_time'])
    else:
        l1_line_start_datets = str_to_date(l1_last_line['start_time'])
        l1_line_end_datets = str_to_date(l1_last_line['end_time'])

    index = -1

    while True:
        if abs(index-1) >= len(new_l2_lines):
            break
        line = new_l2_lines[index]
        line_start_datets = str_to_date(line['start_time'])
        line_end_datets = str_to_date(line['end_time'])
        if l1_line_start_datets <= line_start_datets < l1_line_end_datets:
            new_line_list.append(line)
            # if line_start_datets == l1_line_start_datets:
            #     pre_line = new_l2_lines[index - 1]
            #     new_line_list.append(pre_line)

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


def filter_new_zs_date_real(date,pre_trade_date):
    filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'real', pre_trade_date)

def  filter_new_zs_date22(date, pre_trade_date):

    filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'day_buy3', pre_trade_date)
    for i in range(1, 3):
        un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
                                                                  '', 'day_buy3', pre_trade_date)
        if un_filter_stock_count == 0:
            break

def  filter_new_zs_date(date, pre_trade_date):

    filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'day_buy3', pre_trade_date)
    for i in range(1, 3):
        un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
                                                                  '', 'day_buy3', pre_trade_date)
        if un_filter_stock_count == 0:
            break

def filter_new_zs_date2(date, pre_trade_date):
    # filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy3', pre_trade_date)
    # for i in range(1, 3):
    #     un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
    #                                                               '', 'buy3', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break
    #
    # filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy2', pre_trade_date)
    # for i in range(1, 3):
    #     un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
    #                                                               '', 'buy2', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break
    #
    # filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy1', pre_trade_date)
    # for i in range(1, 3):
    #     un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
    #                                                               '', 'buy1', pre_trade_date)
    #     if un_filter_stock_count == 0:
    #         break

    filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'macd_gold', pre_trade_date)
    for i in range(1, 9):
        un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
                                                                  '', 'macd_gold', pre_trade_date)
        if un_filter_stock_count == 0:
            break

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


def generate_hx_day_stock_list(date,type):
    t_a = get_universe_day_stock_list2(date=date,type=type)
    file_path = 'D:\selected_stocks\\' + date + '_' +type+ '_' + '_hx_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code+',')
        f.write('\n')
    f.close()

def generate_hx_day_stock_list2(date,type):
    t_a = get_universe_day_stock_list2(date=date, type=type)
    file_path = 'D:\selected_stocks\\' + date + '_' +type+ '_' + '_hx_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt.code+',')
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

def filter_real_signal(date):
    tsds = TSDataSource()
    while True:
        send_qq_mail('Filter new zs', 'date:' + date + 'start')
        pre_trade_date = tsds.getPreTradeDate(date)
        filter_new_zs_date_real(date, pre_trade_date)
        send_qq_mail('Filter new zs', 'date:' + date + 'end')

if __name__ == "__main__":
    # filter_real_signal('20260316')
    # filter_past_week_stock_rise('20250630','20250706')
    # filter_week_stocks_rise('20250721')
    # tsds = TSDataSource()
    # dateArr = ['20260615','20260616','20260617','20260618','20260622','20260623']
    # for date in dateArr:
    #     send_qq_mail('Filter new zs', 'date:' + date  + 'start')
    #     pre_trade_date = tsds.getPreTradeDate(date)
    #     filter_up_zs_zg_and_huichou_bupo_stocks_by_date3(date=date,type='day_buy3',isEnterZSLineGG1='1')
    #     filter_up_zs_zg_and_huichou_bupo_stocks_by_date3(date=date, type='day_buy3', isEnterZSLineGG1='2')
    #     send_qq_mail('Filter new zs', 'date:' + date + 'end')
    # analysis_zss(code='600343.SH',date='20260710',freq_l1='30min',type_l1='buy3',pre_trade_date='20260709')
    # analysis_zss(code='601116.SH', date='20251010', freq_l1='30min', pre_trade_date='20251009')
    # analysis_zss(code='002821.SZ', date='20260609',type_l1='', freq_l1='30min', pre_trade_date='20260608')
    # filter_up_zs_zg_macd_stocks_by_date(date='20260416',type='buy2')
    # generate_hx_day_stock_list2('20260420','buy2')
    #  filter_up_zs_zg_stocks_by_date(date='20260603',type='day_buy3',zsSzie=1)
    # filter_up_zs_zg_stocks_by_date333(date='20260713',type='day_buy3')
    filter_up_zs_zg_stocks_by_date222(date='20260713', type='day_buy3')
    # filter_up_zs_zg_stocks_by_date3(date='20260707',type='day_buy3',isEnterZSLineGG1='1')
    # filter_up_zs_zg_and_huichou_bupo_stocks_by_date3(date='20260713', type='day_buy3', isEnterZSLineGG1='1')
    # filter_up_zs_zg_and_huichou_bupo_stocks_by_date3(date='20260713',type='day_buy3',isEnterZSLineGG1='2')
    # filter_up_zs_zg_stocks_by_date5(date='20260522',type='day_buy3')
    # filter_up_zs_zg_stocks_by_date(date='20260608',type='day_buy3',zsSzie=1)
    # filter_up_zs_zg_stocks_by_date2(date='20260706', type='day_buy3')

