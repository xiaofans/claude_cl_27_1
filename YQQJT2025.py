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
from db.basic.TwoLevelUniverseModel3 import create_stock_universe_item
from db.basic.TwoLevelUniverseModel3 import get_universe_day_stock_list3
from db.basic.TwoLevelUniverseModel3 import remove_universe_stock
from db.basic.TwoLevelUniverseModel3 import get_universe_day_stock_list2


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
            dict['type'] = c.subType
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
    stock_l1_cursor = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1,freq=freq_l1)
    stock_l1_dict = cook_cursor(stock_l1_cursor)
    random.shuffle(stock_l1_dict)
    t_count = 12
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
    stock_list = get_day_record_freq_subtype(date=date, type='buy', subType=type_l1,freq=freq_l1)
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
        # if code != '603918.SH':
        #     continue
        try:
            new_zs_list, new_line_list, l2signal,feature_dict = analysis_zss(code=code, date=date, freq_l1=freq_l1,pre_trade_date=pre_trade_date)
        except Exception as e:
            traceback.print_exc()
            continue
        l1_date = ''
        if len(new_zs_list) == 0:
            growType = 'line'
        elif len(new_line_list) == 1 and len(new_zs_list) > 0:
            growType = 'zs'
        else:
            growType = 'zs_line'
        growLineSize = len(new_line_list)
        growZSSize = len(new_zs_list)
        try:
            remove_universe_stock(code=str(code), date=str(date), freq=str(freq_l1),
                                  type=str(type_l1))
            create_stock_universe_item(code=str(code), date=str(date), type=str(type_l1),freq=str(freq_l1),l2signal=str(l2signal),growType=str(growType),growLineSize=str(growLineSize),growZSSize=str(growZSSize),featureText=str(feature_dict))
        except Exception as e:
            print(e)


def analysis_zss(code, date, freq_l1,pre_trade_date):
    tsds = TSDataSource()
    zs_index = -1
    new_zs_list = []
    new_line_list = []
    l2signal = ''
    dft = tsds.getStockInfoFreq2(code, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2), date,
                                '1min', 24)
    dft = dft.dropna().reset_index()
    freq = '1min'
    print('Start make fenxing')
    fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
    print('end make fenxing')
    fx_df_0 = fx_df.copy()
    fx_df_1 = fx_df.copy()
    fx_df_2 = fx_df.copy()
    df1, lines, pro_a, trails,buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0, lines=[])
    df1_l1, lines_l1, pro_a_l1, trails_l1,buy_list_l1 = c1_buy_sell(code=code, date=date, dft=fx_df_1, freq=freq, level=1,
                                                        lines=lines)
    df1_l2, lines_l2, pro_a_l2, trails_l2,buy_list_l2 = c1_buy_sell(code=code, date=date, dft=fx_df_2, freq=freq, level=2,
                                                        lines=lines_l1)

    last_line = lines_l2[-1]
    pre_line = lines_l2[-2]
    upRate = round((pre_line['end_price'] / pre_line['start_price'] - 1) * 100, 2)
    upForce = seg_force(pre_line)
    downRate = round((last_line['start_price'] / last_line['end_price'] - 1) * 100, 2)
    l1_last_line_start_time = last_line['start_time']
    print('last_line_start_date:', last_line['start_time'])
    isTwoZSDown = False
    if len(pro_a_l2) >=3:
        zs1 = eval(pro_a_l2[-1])
        zs2 = eval(pro_a_l2[-2])
        if float(zs1['zg']) < float(zs2['zg']) and float(zs1['zd']) < float(zs2['zd']):
            isTwoZSDown = True
    l1_compare_date_ts = str_to_date(l1_last_line_start_time)
    # 查找中枢
    # new_l2_buy_list, new_l2_zss, new_l2_lines = w_cl_zs_fx(code=code, date=date, freq=freq_l2)
    new_l2_buy_list = buy_list_l1
    new_l2_zss = pro_a_l1
    new_l2_lines = lines_l1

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
    if len(new_l2_zss) < 2:
        print('error')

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

    l1_last_line = lines_l2[-1]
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

    print('new_line_list_1:', len(new_line_list))

    macdNearZero,macdDifDeaNearZero,goldCross = cal_signals(code=code,date=date,pre_trade_date=pre_trade_date)
    feature_dict = {}
    feature_dict['upRate'] = upRate
    feature_dict['upForce'] = upForce
    feature_dict['isTwoZSDown']  = isTwoZSDown
    feature_dict['macdNearZero'] = macdNearZero
    feature_dict['macdDifDeaNearZero'] = macdDifDeaNearZero
    feature_dict['goldCross'] = goldCross
    return new_zs_list, new_line_list,l2signal,feature_dict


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

    tsds = TSDataSource()
    filter_stocks_multiprocess(date, '30min', '5min', '1min', '', 'buy3', pre_trade_date)
    for i in range(1, 9):
        un_filter_stock_count = check_filter_stocks_multi_process(date, '30min', '5min', 'min',
                                                                  '', 'buy3', pre_trade_date)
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


def generate_hx_day_stock_list(date):
    t_a = []
    t1 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy3', kind=0)
    t2 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy3', kind=1)
    t3 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy3', kind=2)

    t4 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy2', kind=0)
    t5 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy2', kind=1)
    t6 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy2', kind=2)

    t7 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy1', kind=0)
    t8 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy1', kind=1)
    t9 = push_hx_day_stock_list(date=date, l1freq='60min', l1type='buy1', kind=2)

    for s in t1:
        t_a.append(s)
    for s in t2:
        t_a.append(s)
    for s in t3:
        t_a.append(s)
    for s in t4:
        t_a.append(s)
    for s in t5:
        t_a.append(s)
    for s in t6:
        t_a.append(s)
    for s in t7:
        t_a.append(s)
    for s in t8:
        t_a.append(s)
    for s in t9:
        t_a.append(s)

    file_path = 'D:\selected_stocks\\' + date + '_' + '_' + '_hx_list.txt'
    f = open(file_path, 'w')
    for tt in t_a:
        f.write(tt['code'])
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
            start_price = tsds.getStockPrice(code=code,startDate=tsds.getStartByEdate2(date,1920),endDate=date)
            end_price = es_hy.getCurrentPrice(code=code)
            print('code:',code,'start_price:',start_price,'end_price:',end_price)
            r = (float(end_price)/float(start_price) - 1) * 100
            print('code:',code,'rise:',r)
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



if __name__ == "__main__":
    # filter_week_stocks_rise('20250512')
    tsds = TSDataSource()
    dateArr = ['20250512']
    for date in dateArr:
        send_qq_mail('Filter new zs','date:'+date+'start')
        pre_trade_date = tsds.getPreTradeDate(date)
        filter_new_zs_date(date,tsds.formatDateDB(pre_trade_date))
        send_qq_mail('Filter new zs', 'date:' + date + 'end')

