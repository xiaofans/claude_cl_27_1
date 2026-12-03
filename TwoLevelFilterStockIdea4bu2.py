from db.basic.TransferUniverseModel import get_filter_lind_list
from db.basic.TransferUniverseModel import get_filter_stock_info_list
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
from ts_hx_finder_c4 import buy_sell as w_buy_sell
import time
import datetime
from db.basic.TwoLevelUniverseModel2 import create_stock_universe_item
from db.basic.TwoLevelUniverseModel2 import remove_universe_stock
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list3
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list2

from db.basic.TwoLevelStockSignalModel import create_stock_universe_item as add_two_level_signal_stock

from multiprocessing import Pool
import random
import numpy as np
from push.push_mail import send_qq_mail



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

def w_cl_zs_fx_with_ccount(code, date, freq,count):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreqLastHeadCount(code=code, startDate=tsds.getStartByEdate2(tsds.formatDateTS(date)),
                               endDate=tsds.formatDateTS(date), freq=freq,headCount=count)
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


def str_to_date2(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d").timetuple())
    return date_ts

def filter_stocks_multiprocess(date, freq_l1, freq_l2, type_l1, type_l2,freq_l3,type_l3):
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
        p.apply_async(filter_stocks, args=(s,date,freq_l1,freq_l2,type_l1,type_l2,freq_l3,type_l3))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')

def filter_stocks(s,date,freq_l1,freq_l2,type_l1,type_l2,freq_l3,type_l3):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()
    # l1 not grow
    for dict in s:
        print('l1_info:', dict)
        code = dict['code']
        # if code != '603416.SH':
        #     continue
        stock_info_cursor = get_filter_stock_info_list(date=date, code=code, freq=freq_l1, type=type_l1)
        stock_l1_info_dict = cook_cursor(stock_info_cursor)
        re_dict = stock_l1_info_dict[0]
        print('re_dict_l1:', re_dict)
        l1_date = re_dict['date']
        new_zs_list,new_zs_trend,isLastLineAboveZS = analysis_zss(code=code,l1_date=l1_date,date=date,freq_l2=freq_l2)
        # pre_new_zs_list,pre_new_zs_trend = analysis_zss(code=code,l1_date=l1_date,date=pre_trade_Date,freq_l2=freq_l2)
        if len(new_zs_list) > 0  and new_zs_trend == 'down':
            try:
                #次级别3买
                buy_list = w_cl_zs_fx(code=code,date=date,freq=freq_l3)
                # pre_trade_Date = tsds.formatDateDB(tsds.getPreTradeDate(tsds.formatDateTS(date)))
                # c_lines,c_zss = cl_zs_fx(code=code,date=date,freq=freq_l3)
                # c_last_line = c_lines[-1]
                # c_last_zs = eval(c_zss[-1])
                # con1 = c_last_line['end_price'] >= float(c_last_zs['zg'])
                # p_lines,p_zss = cl_zs_fx(code=code,date=pre_trade_Date,freq=freq_l3)
                # p_last_line = p_lines[-1]
                # p_last_zs = eval(p_zss[-1])
                # con2 = p_last_line['end_price'] <  float(p_last_zs['zg'])
                # print('con1:',con1,'con2:',con2)
                if len(buy_list) > 0:
                    print('########################################################################################################')
                    con1 = False
                    buyType = ''
                    for bl in buy_list:
                        buyType = bl['subType']
                        if buyType == 'seg_buy':
                            continue
                        con1 = buyType == 'buy1' or buyType == 'buy2' or buyType == 'buy3'
                    if con1:
                        print('code:', code, 'growed new zs!')
                        remove_universe_stock(code=str(code), date=str(date))
                        create_stock_universe_item(code=str(code), date=str(date), l1date=str(l1_date), l1freq=str(freq_l1),
                                                   l2freq=str(freq_l2),
                                                   l1type=str(type_l1),
                                                   l3freq=str(freq_l3),
                                                   l3type=buyType,
                                                   lastLine='', enterLines='',
                                                   newZS=str(new_zs_list), extendZS='')
            except Exception as e:
                print(e)

def analysis_zss(code,l1_date,date,freq_l2):
    l1_compare_date_ts = str_to_date2(l1_date)
    l2_lines, l2_zss = cl_zs_fx(code=code, date=l1_date, freq=freq_l2)

    if len(l2_zss) == 0:
        print('error')

    last_zs = eval(l2_zss[-1])
    last_zs_start_datets = str_to_date(last_zs['start_time'])
    last_zs_end_datets = str_to_date(last_zs['end_time'])

    # 查找中枢
    new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)
    if len(new_l2_zss) < 2:
        print('error')

    index = -1
    l1_zs_count = 0
    extend_zs_list = []
    new_zs_list = []
    enter_lines = []

    while True:
        if abs(index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[index])
        print('zs:', zs)
        zs_start_datets = str_to_date(zs['start_time'])
        zs_end_datets = str_to_date(zs['end_time'])
        is_zs_contains_l1_date =  zs_start_datets < l1_compare_date_ts and l1_compare_date_ts < zs_end_datets
        if is_zs_contains_l1_date:
            extend_zs_list.append(zs)
            index = index - 1
            continue
        if zs_start_datets == last_zs_start_datets:
            if zs_end_datets == last_zs_end_datets:
                break
            else:
                extend_zs_list.append(zs)
        else:
            if zs_start_datets > last_zs_start_datets and zs_end_datets > last_zs_end_datets:
                new_zs_list.append(zs)
                index2 = -1
                while True:
                    if abs(index2) > len(new_l2_lines):
                        break
                    new_l2_line = new_l2_lines[index2]
                    if new_l2_line['end_time'] == zs['start_time']:
                        enter_lines.append(new_l2_line)
                        break
                    index2 = index2 - 1

        index = index - 1

    last_line = new_l2_lines[-1]

    print('extend_zs_list:', extend_zs_list)
    print('new_zs_list:', new_zs_list)
    new_zs_trend = 'down'
    isLastLineAboveZS = False
    if len(new_zs_list) == 0:
        new_zs_trend = 'none'
    elif len(new_zs_list) == 1:
        new_last_zs = eval(new_l2_zss[-1])
        new_pre_last_zs = eval(new_l2_zss[-2])
        if new_last_zs['zg'] < new_pre_last_zs['zg']:
            new_zs_trend = 'down'
        else:
            new_zs_trend = 'up'
        try:
            isLastLineAboveZS = float(last_line['end_price']) >= float(new_last_zs['zg'])
            print('last_line_price', last_line['end_price'], 'zg', new_last_zs['zg'])
        except Exception as e:
            print(e)
    else:
        i = -1
        while True:
            if abs(i) > len(new_zs_list):
                break
            new_last_zs = eval(new_l2_zss[i])
            new_pre_last_zs = eval(new_l2_zss[i-1])
            if new_last_zs['zg'] < new_pre_last_zs['zg']:
                new_zs_trend = 'down'
            else:
                new_zs_trend = 'up'
                break
            i -= 1
        try:
            isLastLineAboveZS = float(last_line['end_price']) >= float(new_last_zs['zg'])
            print('last_line_price', last_line['end_price'], 'zg', new_last_zs['zg'])
        except Exception as e:
            print(e)
    # remove_universe_stock(code=str(code), date=str(date))
    # create_stock_universe_item(code=str(code), date=str(date), l1date=str(l1_date), l1freq=str(freq_l1),
    #                            l2freq=str(freq_l2),
    #                            l1type=str(type_l1), lastLine=str(last_line), enterLines=str(enter_lines),
    #                            newZS=str(new_zs_list), extendZS=str(extend_zs_list))
    return new_zs_list,new_zs_trend,isLastLineAboveZS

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

def filter_daily_stocks_and_push(date):
    filter_stocks_multiprocess(date, '30min', '5min', 'buy3', 'buy1', '1min', 'buy3')
    filter_stocks_multiprocess(date, '60min', '15min', 'buy3', 'buy1', '5min', 'buy3')
    stock_list = get_universe_day_stock_list2(date=date)
    print(stock_list)
    p_t = []
    for s in stock_list:
        d = {}
        d['code'] = s.code
        d['l1type'] = s.l1type
        d['l3type'] = s.l3type
        d['l1freq'] = s.l1freq
        d['l2freq'] = s.l2freq
        d['l3freq'] = s.l3freq
        p_t.append(d)
    send_qq_mail('测试运行',str(p_t))




if __name__ == "__main__":
    for i in range(1,240):
        print('i:',i)
        w_cl_zs_fx_with_ccount(code='301029.SZ',date='2023-08-05',freq='1min',count=i)
    # filter_daily_stocks_and_push('2023-07-27')
    # tsds = TSDataSource()
    # dateArr = tsds.getTradeDate('20230101','20230731')
    # for date in dateArr:
    #     date_db = tsds.formatDateDB(date)
    #     freq_l1 = 'D'
    #     freq_l2 = '5min'
    #     type_l1 = 'buy3'
    #     type_l2 = 'buy1'
    #     freq_l3 = '1min'
    #     type_l3 = 'buy3'
    #     filter_stocks_multiprocess(date_db, freq_l1, freq_l2, type_l1, type_l2,freq_l3,type_l3)

    # try:
    #     filter_new_zs_stocks('2023-01-04')
    # except Exception as e:
    #     print(e)