from db.basic.FilterKindStockModel import get_filter_lind_list
from db.basic.FilterKindStockModel import get_filter_stock_info_list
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
from db.basic.ZSSNumDayRecordModel import add_zss_num__stock
from db.basic.ZSSNumDayRecordModel import delete_stock_zs_num

from db.basic.ZSSDayRecordModel import add_zss_stock
from db.basic.ZSSDayRecordModel import delete_stock_zs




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

def str_to_date3(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y%m%d").timetuple())
    return date_ts

def str_to_date2(date_str):
    date_ts = time.mktime(datetime.datetime.strptime(date_str, "%Y-%m-%d").timetuple())
    return date_ts

def filter_stocks_multiprocess(date, freq_l1, freq_l2, type_l1):
    print('TwoLevelFilterStock','date:',date,'freq_l1:',freq_l1)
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
        p.apply_async(filter_stocks, args=(s,date,freq_l1,freq_l2,type_l1))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')

def filter_stocks(s,date,freq_l1,freq_l2,type_l1):
    print('TwoLevelFilterStock')
    tsds = TSDataSource()
    # l1 not grow
    try:
        for dict in s:
            print('l1_info:', dict)
            code = dict['code']
            # if code != '000980.SZ':
            #     continue
            stock_info_cursor = get_filter_stock_info_list(date=date, code=code, freq=freq_l1, type=type_l1)
            stock_l1_info_dict = cook_cursor(stock_info_cursor)
            print(stock_l1_info_dict)
            re_dict = stock_l1_info_dict[0]
            print('re_dict_l1:', re_dict)
            l1_date = re_dict['date']
            pre_trade_date = tsds.formatDateDB(tsds.getPreTradeDate(tsds.formatDateTS(date)))
            print('code:', code, 'date:', date, 'pre_trade_date:', pre_trade_date)
            pre_extend_zs_list, pre_new_zs_list, pre_new_zs_trend, pre_l1_down_rate = analysis_zss(code=code,
                                                                                               l1_date=l1_date,
                                                                                               date=pre_trade_date,
                                                                                               freq_l2=freq_l2,
                                                                                               freq_l1=freq_l1)
            extend_zs_list, new_zs_list, new_zs_trend, l1_down_rate = analysis_zss(code=code, l1_date=l1_date,
                                                                                   date=date, freq_l2=freq_l2,
                                                                                   freq_l1=freq_l1)
            if len(pre_new_zs_list) + 1 == len(new_zs_list):
                last_zs = new_zs_list[0]
                delete_stock_zs(code=str(code), date=str(date), freq=str(freq_l2))
                add_zss_stock(code=str(code), date=str(date), freq=str(freq_l2), state='new', zd=str(last_zs['zd']),
                              dd=str(last_zs['dd']), zg=str(last_zs['zg']), gg=str(last_zs['gg']))
            else:
                # isZSGrowing,being_zs,being_zs_type = analysis_being_zss(code=str(code),date=str(pre_trade_date),l1_date=str(l1_date),freq_l2=str(freq_l2),freq_l1=str(freq_l1))
                isZSGrowing_new,being_zs_new,being_zs_type = analysis_being_zss(code=str(code),date=str(date),l1_date=str(l1_date),freq_l2=str(freq_l2),freq_l1=str(freq_l1))
                if  isZSGrowing_new:
                    being_zs_state = 'being_new'
                    if being_zs_type == 'b2':
                        being_zs_state = 'being_new2'
                    delete_stock_zs(code=str(code), date=str(date), freq=str(freq_l2))
                    add_zss_stock(code=str(code), date=str(date), freq=str(freq_l2), state=str(being_zs_state), zd=str(being_zs_new['zd']),
                                  dd=str(being_zs_new['dd']), zg=str(being_zs_new['zg']), gg=str(being_zs_new['gg']))
            print('new_zs_list_size:', len(new_zs_list),'pre_new_zs_list_size:',len(pre_new_zs_list))
            extend_zs_num = len(extend_zs_list)
            new_zs_num = len(new_zs_list)
            if new_zs_trend == 'down':
                is_all_down = '1'
            else:
                is_all_down = '0'
            delete_stock_zs_num(code=str(code), date=str(date), l1_freq=str(freq_l1), freq=freq_l2,
                                l1_type=str(type_l1))
            add_zss_num__stock(code=str(code),
                               date=str(date),
                               freq=str(freq_l2),
                               l1_freq=str(freq_l1),
                               l1_type=str(type_l1),
                               extend_zs_num=str(extend_zs_num),
                               new_zs_num=str(new_zs_num),
                               is_all_down=is_all_down,
                               l1_down_rate=l1_down_rate)
    except Exception as e:
        print(e)



def analysis_being_zss(code,l1_date,date,freq_l2,freq_l1):
    isZSGrowing = False
    being_zs = {}
    being_zs_type = 'b1'
    # 查找中枢
    new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)
    if len(new_l2_zss) == 0:
        return isZSGrowing,being_zs
    if len(new_l2_lines) < 10:
        return isZSGrowing,being_zs
    new_last_zs = eval(new_l2_zss[-1])
    zs_time_con = new_last_zs['end_time'] == new_l2_lines[-4]['end_time']
    line_down_con = new_l2_lines[-3]['start_price'] > new_l2_lines[-3]['end_price']
    line_up_con = new_l2_lines[-2]['start_price'] < new_l2_lines[-2]['end_price']
    line_down_con2 = new_l2_lines[-1]['start_price'] > new_l2_lines[-1]['end_price']
    isZSGrowing = zs_time_con and line_down_con and line_up_con and line_down_con2
    if isZSGrowing:
        being_zs['zd'] = max(new_l2_lines[-3]['end_price'],new_l2_lines[-1]['end_price'])
        being_zs['dd'] = min(new_l2_lines[-3]['end_price'],new_l2_lines[-1]['end_price'])
        being_zs['zg'] = new_l2_lines[-2]['end_price']
        being_zs['gg'] = new_l2_lines[-2]['end_price']
        being_zs_type = 'b1'
    if not isZSGrowing:
        zs_time_con = new_last_zs['end_time'] == new_l2_lines[-5]['end_time']
        line_down_con = new_l2_lines[-4]['start_price'] > new_l2_lines[-4]['end_price']
        line_up_con = new_l2_lines[-3]['start_price'] < new_l2_lines[-3]['end_price']
        line_down_con2 = new_l2_lines[-2]['start_price'] > new_l2_lines[-2]['end_price']
        line_up_con2 = new_l2_lines[-1]['start_price'] < new_l2_lines[-1]['end_price']
        isZSGrowing = zs_time_con and line_down_con and line_up_con and line_down_con2 and line_up_con2
        being_zs_type = 'b2'
    return isZSGrowing,being_zs,being_zs_type

def analysis_zss(code,l1_date,date,freq_l2,freq_l1):
    # l1_compare_date_ts = str_to_date2(l1_date)
    l2_lines, l2_zss = cl_zs_fx(code=code, date=l1_date, freq=freq_l1)

    if len(l2_zss) == 0:
        print('error')

    last_zs = eval(l2_zss[-1])
    last_line = l2_lines[-1]
    l1_down_rate = (float(last_line['start_price']) / float(last_line['end_price']) -1 )  * 100
    print('last_line:',last_line)
    if freq_l1 == 'D':
        last_line_start_date_ts = str_to_date3(last_line['start_time'])
    else:
        last_line_start_date_ts = str_to_date(last_line['start_time'])
    # last_zs_start_datets = str_to_date(last_zs['start_time'])
    # last_zs_end_datets = str_to_date(last_zs['end_time'])

    # 查找中枢
    new_l2_lines, new_l2_zss = cl_zs_fx(code=code, date=date, freq=freq_l2)
    if len(new_l2_zss) < 2:
        print('error')

    index = -1
    l1_zs_count = 0
    extend_zs_list = []
    new_zs_list = []
    being_new_zs_list = []
    # enter_lines = []


    while True:
        if abs(index) >= len(new_l2_zss):
            break

        zs = eval(new_l2_zss[index])
        print('zs:', zs)
        zs_start_datets = str_to_date(zs['start_time'])
        zs_end_datets = str_to_date(zs['end_time'])
        if zs_start_datets > last_line_start_date_ts:
            new_zs_list.append(zs)
        else:
            print('break')
            break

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
    else:
        i = -1
        while True:
            if abs(i) > len(new_zs_list):
                break
            new_last_zs = eval(new_l2_zss[i])
            new_pre_last_zs = eval(new_l2_zss[i-1])
            if new_last_zs['gg'] < new_pre_last_zs['gg']:
                new_zs_trend = 'down'
            else:
                new_zs_trend = 'up'
                break
            i -= 1

    return extend_zs_list,new_zs_list,new_zs_trend,l1_down_rate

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


def seg_force(seg):
    print(seg)
    return 1000 * abs(seg['end_price'] / seg['start_price'] - 1) / (seg['end_index'] - seg['start_index'])

if __name__ == "__main__":
    w_cl_zs_fx(code='002728.SZ',date='2023-01-20',freq='30min')
    # tsds = TSDataSource()
    # dateArr = tsds.getTradeDate('20230802','20230831')
    # for date in dateArr:
    #     date_db = tsds.formatDateDB(date)
    #
    #     freq_l1 = '30min'
    #     freq_l2 = '15min'
    #     type_l1 = 'buy3'
    #     filter_stocks_multiprocess(date_db, freq_l1, freq_l2, type_l1)

    #     freq_l1 = 'D'
    #     freq_l2 = '30min'
    #     type_l1 = 'buy2'
    #     filter_stocks_multiprocess(date_db, freq_l1, freq_l2, type_l1)
    #
    #     freq_l1 = 'D'
    #     freq_l2 = '30min'
    #     type_l1 = 'buy3'
    #     filter_stocks_multiprocess(date_db, freq_l1, freq_l2, type_l1)






