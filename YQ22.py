from db.basic.TransferUniverseModel import get_filter_lind_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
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
from ts_hx_finder_c5 import buy_sell as w_buy_sell
from py_ts6 import calculate_macd_near_zero_with_dates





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
            dict['filter_kind_date'] = c.filter_kind_date
            dict['kind'] = c.kind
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

def filter_stocks_multiprocess(date, freq_l1, freq_l2,freq_l3, type_l1,pre_trade_date):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()

    # l1 not grow
    stock_l1_cursor = get_filter_lind_list(date=date, kind='not_grow', freq=freq_l1,type=type_l1)
    stock_l1_dict = cook_cursor(stock_l1_cursor)
    random.shuffle(stock_l1_dict)
    t_count = 30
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
        p.apply_async(filter_stocks, args=(s,date,freq_l1,freq_l2,freq_l3,type_l1,pre_trade_date))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')

def filter_stocks(s,date,freq_l1,freq_l2,freq_l3,type_l1,pre_trade_date):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()
    # l1 not grow
    for dict in s:
        print('l1_info:', dict)
        code = dict['code']
        # if code != '002868.SZ':
        #     continue
        # stock_info_cursor = get_filter_stock_info_list(date=date, code=code, freq=freq_l1, type=type_l1)
        # stock_l1_info_dict = cook_cursor(stock_info_cursor)
        # re_dict = stock_l1_info_dict[0]
        # print('re_dict_l1:', re_dict)
        # l1_date = re_dict['date']
        try:
            new_zs_list,new_line_list,isL3Finished,buyType,l3zsTrend,downRate,macdNearZero = analysis_zss(code=code,date=date,freq_l1=freq_l1,freq_l2=freq_l2,freq_l3=freq_l3,pre_trade_date=pre_trade_date)
        except Exception as e:
            print(e)
            continue
        # pre_trade_Date = tsds.formatDateDB(tsds.getPreTradeDate(tsds.formatDateTS(date)))
        # pre_new_zs_list,pre_new_zs_trend,pre_last_line = analysis_zss(code=code,l1_date=l1_date,date=pre_trade_date,freq_l2=freq_l2)
        l1_date = ''
        if (isL3Finished or buyType != ''):
            # print('code:',code,'growed new zs!')
            growType = ''
            if len(new_zs_list) == 0:
                growType = 'line'
            elif len(new_line_list) == 1 and len(new_zs_list) > 0:
                growType = 'zs'
            else:
                growType = 'zs_line'
            remove_universe_stock2(code=str(code), date=str(date),l1freq=str(freq_l1),l2freq=str(freq_l2),l3freq=str(freq_l3),l1type=str(type_l1),growType=str(growType))
            create_stock_universe_item(code=str(code), date=str(date), l1date=str(l1_date), l1freq=str(freq_l1),
                                       l2freq=str(freq_l2),
                                       l1type=str(type_l1), growType=str(growType),
                                       growInfo=str(new_zs_list)+','+str(new_line_list),growSize=str(len(new_zs_list)),l3freq=str(freq_l3),clsignal=str(buyType),downRate=str(downRate),macdNearZero=str(macdNearZero),l3zsFinished=str(isL3Finished),growLineSize=str(len(new_line_list)),l3zsTrend=str(l3zsTrend))
        # else:
        #     new_line_list, isL3Finished,buyType,downRate,macdNearZero = analysis_lines(code=code, date=date, freq_l2=freq_l2,
        #                                              freq_l3=freq_l3,freq_l1=freq_l1,pre_trade_date=pre_trade_date)
        #     if len(new_line_list) >=3  and (isL3Finished or buyType != ''):
        #         print('code:', code, 'growed new zs!')
        #         remove_universe_stock2(code=str(code), date=str(date), l1freq=str(freq_l1), l2freq=str(freq_l2),l3freq=str(freq_l3),l1type=str(type_l1),growType=str('line'))
        #         create_stock_universe_item(code=str(code), date=str(date), l1date=str(l1_date), l1freq=str(freq_l1),
        #                                    l2freq=str(freq_l2),
        #                                    l1type=str(type_l1), growType=str('line'),
        #                                    growInfo=str(new_line_list), growSize=str(len(new_line_list)), l3freq=freq_l3,clsignal=str(buyType),downRate=str(downRate),macdNearZero=str(macdNearZero),l3zsFinished=str(isL3Finished))


def analysis_zss(code,date,freq_l1,freq_l2,freq_l3,pre_trade_date):
    # day_lines, day_zss = cl_zs_fx(code=code, date=l1_date, freq=freq_l2)
    # if len(day_zss) == 0:
    #     return [],False
    # d_zs = eval(day_zss[-1])
    # if d_zs['finished'] == '0':
    #     return [],False

    l1_lines, l1_zss = cl_zs_fx(code=code, date=date, freq=freq_l1)
    last_line = l1_lines[-1]
    downRate = round((last_line['start_price'] / last_line['end_price'] -1) * 100,2)
    l1_last_line_start_time = last_line['start_time']
    print('last_line_start_date:',last_line['start_time'])
    if freq_l1 == 'D':
        l1_compare_date_ts = str_to_date3(l1_last_line_start_time)
    else:
        l1_compare_date_ts = str_to_date(l1_last_line_start_time)
    # 查找中枢
    new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)
    if len(new_l2_zss) < 2:
        print('error')

    index = -1
    new_zs_list = []

    # 下上下三段式
    isZSGrowing = False
    isFreqL3Finished = False
    buyType = ''
    macdNearZero = False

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
        if abs(index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[index])
        print('zs:', zs)
        # zs2 = eval(new_l2_zss[index-1])
        zs_start_datets = str_to_date(zs['start_time'])
        # zs2_start_datets = str_to_date(zs2['start_time'])
        if zs_start_datets > l1_compare_date_ts:
            zs_start_time = zs['start_time']
            lindex = -1
            while True:
                if abs(lindex) >= len(new_l2_lines):
                    break
                line = new_l2_lines[lindex]
                if line['end_time'] == zs_start_time:
                    if str_to_date(line['start_time']) > l1_compare_date_ts:
                        new_zs_list.append(zs)
                        break
                lindex = lindex - 1
        else:
            break
        index = index - 1


    print('new_zs_list:', len(new_zs_list))



    l1_last_line = l1_lines[-1]
    l1_line_start_datets = str_to_date(l1_last_line['start_time'])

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


    if len(new_zs_list) > 0:
        cook_new_line_list = []
        new_last_zs = new_zs_list[-1]
        new_zs_end_time = new_last_zs['end_time']
        for line in new_line_list:
            if str_to_date(line['start_time']) >= str_to_date(new_zs_end_time):
                cook_new_line_list.append(line)
        new_line_list = cook_new_line_list
    print('new_line_list:', new_line_list)

    if len(new_line_list) >= 3 or (len(new_zs_list) > 0 and len(new_line_list) == 1):
        tsds = TSDataSource()
        near_zero_days, near_zero_dates = calculate_macd_near_zero_with_dates(stock_code=code, date=date)
        print('stock:', code, 'near_zero_dates:', near_zero_dates, 'pre_trade_date:', pre_trade_date)
        if len(near_zero_dates) > 0 and near_zero_dates[-1] == tsds.formatDateTS(pre_trade_date):
            macdNearZero = True
        # new_l3_lines, new_l3_zss = cl_zs_fx(code=code, date=date, freq=freq_l3)
        # last_l3_zs = eval(new_l3_zss[-1])
        # print(last_l3_zs)
        # isFreqL3Finished = last_l3_zs['finished'] == '1'
        # print('isFreqL3Finished!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!:',isFreqL3Finished)

        buy_list,pro_a,lines = w_cl_zs_fx(code=code, date=date, freq=freq_l3)
        buy_list_pre,pro_a_pre,lines_pre = w_cl_zs_fx(code=code, date=pre_trade_date, freq=freq_l3)

        # last_l3_zs = eval(pro_a[-1])
        # print(last_l3_zs)
        # isFreqL3Finished = last_l3_zs['finished'] == '1'
        # print('isFreqL3Finished!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!:', isFreqL3Finished)

        # buy3 将要finish
        # buy1,buy2 finish之后的买点
        is_last_zs_trend_down = True
        if isFreqL3Finished == False:
            if len(pro_a) >= 3:
                zs1 = eval(pro_a[-1])
                zs1_pre = eval(pro_a_pre[-1])
                zs2 = eval(pro_a[-2])
                zs3 = eval(pro_a[-3])
                if zs1['zg'] > zs2['zg'] and zs1['dd'] > zs2['dd'] and zs3['zg'] > zs2['zg'] and zs3['zd'] > zs2['zd'] and zs1_pre['start_time'] != zs1['start_time']:
                    isFreqL3Finished = True
                    buyType = 'two_zs_up_begin'
                if str_to_date(zs1['start_time']) == str_to_date(zs1_pre['start_time']) and zs1['zg'] < zs2['zg'] and zs1['zd'] < zs2['zd'] and \
                        lines[-1]['end_price'] >= float(zs1['zg']) > lines_pre[-1]['end_price']:
                    isFreqL3Finished = True
                    buyType = 'buy3_like_o'
                elif str_to_date(zs1['start_time']) > str_to_date(zs1_pre['start_time']) and lines[-1]['end_price'] >= float(zs1['zg']):
                    isFreqL3Finished = True
                    buyType = 'buy3_like_n'
                if zs1['zg'] > zs2['zg'] and zs1['zd'] > zs2['zd']:
                    is_last_zs_trend_down = False

        print('isFreqL3Finished CHECK2!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!:',isFreqL3Finished)


        print('buy_list:',buy_list)
        if len(buy_list) >= 0:
            print(
                '########################################################################################################')
            con1 = False
            for bl in buy_list:
                if bl['subType'] == 'seg_buy' or bl['subType'] == 'seg_sell':
                    continue
                buyType = bl['subType']
            print('buy_type_1:',buyType)
            if buyType == '':
                for bl in buy_list:
                    buyType = bl['subType']
            print('buy_type_2:',buyType)
            if buyType == 'buy3':
                isFreqL3Finished = True
            l3zsTrend = 'down'
            if not  is_last_zs_trend_down:
                l3zsTrend = 'up'
    return new_zs_list,new_line_list,isFreqL3Finished,buyType,l3zsTrend,downRate,macdNearZero


#次级别产生下上下 代表完成
def analysis_lines(code,date,freq_l1,freq_l2,freq_l3,pre_trade_date):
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
    print('l1_last_line_start_time:',l1_last_line['start_time'],'l1_last_line_end_time:',l1_last_line['end_time'])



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
        print('l1_line_finishing:',l1_line_finishing)
        if l1_line_finishing:

            buy_list, pro_a, lines = w_cl_zs_fx(code=code, date=date, freq=freq_l3)
            # new_l3_lines, new_l3_zss = cl_zs_fx(code=code, date=date, freq=freq_l3)
            last_l3_zs = eval(pro_a[-1])
            print(last_l3_zs)
            isFreqL3Finished = last_l3_zs['finished'] == '1'
            print('isFreqL3Finished!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!:',isFreqL3Finished)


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
                print('buy_type_2:',buyType)

                if buyType != '':
                    near_zero_days, near_zero_dates = calculate_macd_near_zero_with_dates(stock_code=code, date=date)
                    print('stock:', code, 'near_zero_dates:', near_zero_dates, 'pre_trade_date:', pre_trade_date)
                    if len(near_zero_dates) > 0 and near_zero_dates[-1] == pre_trade_date:
                        macdNearZero = True
    return new_line_list,isFreqL3Finished,buyType,downRate,macdNearZero

def filter_new_zs_stocks(date,freql2):
    filter_stock_arr = []
    tsds = TSDataSource()
    datets = tsds.formatDateTS(date)
    predatets = tsds.getPreTradeDate(datets)
    stockcursor = get_universe_day_stock_list2(date=date,freql2=freql2)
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

        stockcursor2 = get_universe_day_stock_list3(date=tsds.formatDateDB(predatets),code=sc.code,freql2=freql2)
        for sc2 in stockcursor2:
            print('processing2:'+sc2.code)
            newZS2 = eval(sc2.newZS)
            if len(newZS2) +1 == len(newZS):
                if sc2.code not in filter_stock_arr:
                    filter_stock_arr.append(sc2.code)
                    add_two_level_signal_stock(code=sc2.code,date=date,type=sc2.l1type,freql1=sc2.l1freq,freql2=sc2.l2freq,zstrendl2=trend,linetrendl2=lineTrend,l1date=sc.l1date)
    print(filter_stock_arr)


def filter_new_zs_date(date,pre_trade_date):
    freq_arr = ['D','60min','30min']
    type_arr = ['buy1', 'buy2', 'buy3']
    sub_freq_dict = {}
    sub_freq_dict['D'] = ['60min']
    sub_freq_dict['60min'] = ['15min']
    sub_freq_dict['30min'] = ['5min']

    tsds = TSDataSource()
    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', 'buy3', pre_trade_date)
    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '1min', 'buy3', pre_trade_date)

    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', 'buy2', pre_trade_date)
    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '1min', 'buy2', pre_trade_date)

    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', 'buy1', pre_trade_date)
    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '1min', 'buy1', pre_trade_date)

    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '5min', 'seg_buy', pre_trade_date)
    filter_stocks_multiprocess(tsds.formatDateDB(date), '60min', '15min', '1min', 'seg_buy', pre_trade_date
                               )


if __name__ == "__main__":
    # analysis_zss(code='002356.SZ',date='2024-01-16',freq_l1='60min',freq_l2='15min',freq_l3='1min',pre_trade_date='20240115')
    # analysis_lines(code='601360.SH',date='2023-12-06',freq_l1='60min',freq_l2='15min',freq_l3='1min')
    tsds = TSDataSource()
    # dateArr = tsds.getTradeDate('20231201','20231231')
    dateArr = ['20240119']
    for date in dateArr:
        send_qq_mail('Filter new zs','date:'+date+'start')
        pre_trade_date = tsds.getPreTradeDate(date)
        filter_new_zs_date(date,tsds.formatDateDB(pre_trade_date))
        send_qq_mail('Filter new zs', 'date:' + date + 'end')
