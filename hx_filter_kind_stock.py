import time

import numpy as np

import pandas as pd

from ts_data_source import TSDataSource
from db.basic.FilterKindStockModel import *
from ESHangYe import ESHangYe
from db.basic.DayRecordModel import get_day_record_freq_subtype
from ts_hx_finder_c1 import buy_sell
import talib as ta

from db.basic.StockUniverseModel import create_stock_universe_item
from db.basic.StockUniverseModel import remove_universe_stock
from db.basic.StockUniverseModel import get_universe_day_stock_list
from db.basic.StockUniverseModel import get_universe_day_stock_list2
from db.basic.StockUniverseModel import update_universe_stock

from db.basic.StockUniverseModel import get_signal_universe_stock_info

from db.basic.StockMACDUniverseModel import create_stock_macd_universe_item
from db.basic.StockMACDUniverseModel import remove_universe_macd_stock
from db.basic.StockMACDUniverseModel import get_universe_day_stock_macd_list
from db.basic.StockMACDUniverseModel import get_universe_day_stock_macd_list2
from db.basic.StockModel import get_stocks
from multiprocessing import Pool
import random
from push.push_mail import send_qq_mail
from db.basic.ZeroDaysStockUniverseModel import get_universe_day_stock_list2 as zero_days_get_universe_day_stock_list2
from db.basic.VDaysStockUniverseModel import get_universe_day_stock_list2 as v_days_get_universe_day_stock_list2
from db.basic.MyHoldStockInfoModel import get_hold_stock_type
from db.basic.StockMACDUniverseModel import get_signal_universe_stock_info2
from TwoLevelFilterStockIdea4bu import w_cl_zs_fx
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_info as get_tl_stock_info
from db.basic.ZBSPointDayRecordModel import get_stock_zbs_point_day_list
cache_date = ''
def download_filter_kind_stock(date,filterKindDate,freq,type):
    print('1')
    tsds = TSDataSource()
    dateTS = tsds.formatDateTS(date)
    stock_list = get_day_record_freq_subtype(str(date), 'buy', type, freq)
    stock_code_list = []
    for sl in stock_list:
        if sl.code not in stock_code_list:
            stock_code_list.append(sl.code)
    print('date:',date,'stocks:',stock_code_list)
    for code in stock_code_list:
        df = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(dateTS, 250*4), dateTS, freq)
        df1, lines, pro_a, trails = buy_sell(code=code,date=date,dft=df,freq=freq)
        new_df = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(filterKindDate, 250*4), filterKindDate, freq)
        new_df1, new_lines, new_pro_a, new_trails = buy_sell(code=code, date=date, dft=new_df, freq=freq)
        #not start
        last_line = lines[-1]
        new_last_line = new_lines[-1]
        new_last_line_2 = new_lines[-2]
        if last_line['start_time'] == new_last_line['start_time']:
            # not grow
            create_filter_kind_stock(code=code,date=date,filter_kind_date=tsds.formatDateDB(filterKindDate),freq=freq,type=type,kind='not_grow',info='')
        elif last_line['start_time'] == new_last_line_2['start_time']:
            #growing
            create_filter_kind_stock(code=code, date=date, filter_kind_date=tsds.formatDateDB(filterKindDate),
                                     freq=freq, type=type, kind='growing', info='')
        else:
            create_filter_kind_stock(code=code, date=date, filter_kind_date=tsds.formatDateDB(filterKindDate),
                                     freq=freq, type=type, kind='growed', info='')
            #growed


def download_filter_kind_stock_v2(stockInfo,filterKindDate,freq,type):
    print('1')
    tsds = TSDataSource()
    date = stockInfo['date']
    code = stockInfo['code']
    freq = stockInfo['freq']
    type = stockInfo['type']
    dateTS = tsds.formatDateTS(date)
    df = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(dateTS, 250*4), dateTS, freq)
    df1, lines, pro_a, trails = buy_sell(code=code,date=date,dft=df,freq=freq)
    new_df = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(filterKindDate, 250*4), filterKindDate, freq)
    new_df1, new_lines, new_pro_a, new_trails = buy_sell(code=code, date=date, dft=new_df, freq=freq)
    #not start
    last_line = lines[-1]
    new_last_line = new_lines[-1]
    new_last_line_2 = new_lines[-2]
    if last_line['start_time'] == new_last_line['start_time']:
        # not grow
        create_filter_kind_stock(code=code,date=date,filter_kind_date=tsds.formatDateDB(filterKindDate),freq=freq,type=type,kind='not_grow',info='')
    elif last_line['start_time'] == new_last_line_2['start_time']:
        #growing
        create_filter_kind_stock(code=code, date=date, filter_kind_date=tsds.formatDateDB(filterKindDate),
                                 freq=freq, type=type, kind='growing', info='')
    else:
        create_filter_kind_stock(code=code, date=date, filter_kind_date=tsds.formatDateDB(filterKindDate),
                                 freq=freq, type=type, kind='growed', info='')
        #growed

def download_filter_kind_stock_multi_process_v2(stockInfoArr,filterDate,freq,type):
    tsds = TSDataSource()
    for stockInfo in stockInfoArr:
        download_filter_kind_stock_v2(stockInfo, filterDate, freq, type)
def download_filter_kind_stock_multi_process(dateArr,filterDate,freq,type):
    tsds = TSDataSource()
    for date in dateArr:
        download_filter_kind_stock(tsds.formatDateDB(date), filterDate, freq, type)
def filter_stocks(filterDate,filterRangeCount,freq,type):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDateCount(filterDate,filterRangeCount)
    for date in dateArr:
        download_filter_kind_stock(tsds.formatDateDB(date), filterDate, freq, type)
    filter_macd_gloden(date=tsds.formatDateDB(filterDate),freq=freq,type=type)
def filter_stocks_multi_process(filterDate,filterRangeCount,freq,type):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDateCount(filterDate, filterRangeCount)
    random.shuffle(dateArr)
    t_count = 30
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    split_list = np.array_split(dateArr, t_count)
    p = Pool(t_count)
    print('split_list:', split_list)
    process_list = []
    for s in split_list:
        p.apply_async(download_filter_kind_stock_multi_process, args=(s, filterDate, freq, type,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')
    filter_macd_gloden(date=tsds.formatDateDB(filterDate),freq=freq,type=type)

def filter_stocks_multi_process_v2(filterDate,filterRangeCount,freq,type):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDateCount(filterDate, filterRangeCount)
    all_stocks_list = []
    for date in dateArr:
        print('date:',date)
        dateDB = tsds.formatDateDB(date)
        stock_list = get_day_record_freq_subtype(str(dateDB), 'buy', type, freq)
        stock_code_list = []
        for sl in stock_list:
            if sl.code not in stock_code_list:
                stock_code_list.append(sl.code)
                stock_info_dict = {}
                stock_info_dict['code'] = sl.code
                stock_info_dict['date'] = dateDB
                stock_info_dict['freq'] = freq
                stock_info_dict['type'] = type
                all_stocks_list.append(stock_info_dict)
        print('date:', date, 'stocks:', stock_code_list)
    print(all_stocks_list)
    random.shuffle(all_stocks_list)
    t_count = 30
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    split_list = np.array_split(all_stocks_list, t_count)
    print('split_list:', split_list)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(download_filter_kind_stock_multi_process_v2, args=(s, filterDate, freq, type,))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    # process_list = []
    # for s in split_list:
    #     p.apply_async(download_filter_kind_stock_multi_process_v2, args=(s, filterDate, freq, type,))
    #     # p = Process(target=self.mainRunFreq2, args=(s,))
    #     # p.start()
    #     # p.join()
    # print('Waiting for all subprocesses done...')
    # p.close()
    # p.join()
    # print('All subprocesses done.')
    # filter_macd_gloden_multi_process_v2(date=tsds.formatDateDB(filterDate), freq=freq, type=type)


def filter_macd_gloden_multi_process_v2(date,freq,type):
    tsds = TSDataSource()
    total_arr = []
    stock_arr = get_filter_lind_list(date=date, kind='not_grow', freq=freq, type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    random.shuffle(total_arr)
    stock_count = len(total_arr)
    t_count = 10
    if stock_count < t_count:
        t_count = stock_count
    split_list = np.array_split(total_arr, t_count)

    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(filter_stock_macd_gloden, args=(date,s,freq,type))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')

    # p = Pool(t_count)
    # print('split_list:', split_list)
    # process_list = []
    # for s in split_list:
    #     p.apply_async(filter_stock_macd_gloden, args=(date,s,freq,type))
    #     # p = Process(target=self.mainRunFreq2, args=(s,))
    #     # p.start()
    #     # p.join()
    # print('Waiting for all subprocesses done...')
    # p.close()
    # p.join()
    # print('All subprocesses done.')


def filter_macd_gloden_multi_process_v5(date,isMock,process_index):
    tsds = TSDataSource()
    pre_trade_date =tsds.getPreTradeDate(tsds.formatDateTS(date))
    if isMock:
        stock_arr = get_universe_day_stock_list2(date=tsds.formatDateDB(pre_trade_date))
    else:
        stock_arr = get_universe_day_stock_list2(date=date)
    total_arr = []
    sort_stock_arr = []
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
            s_dict = {}
            s_dict['code'] = s.code
            s_dict['freq'] = s.freq
            s_dict['type'] = s.type
            s_dict['date'] = s.date
            s_dict['gxrank'] = s.gxrank
            sort_stock_arr.append(s_dict)

    split_list_1 = np.array_split(sort_stock_arr, 5)
    if process_index == -1:
        carr = sort_stock_arr
    else:
        carr = split_list_1[process_index]

    if len(carr) == 0:
        return
    stock_count = len(carr)
    t_count = 30
    if stock_count < t_count:
        t_count = stock_count
    split_list = np.array_split(carr, t_count)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(filter_stock_macd_gloden_mock_v5, args=(date, s, isMock, pre_trade_date))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')

def filter_macd_gloden_multi_process_v3(date,freq,type,isMock):
    tsds = TSDataSource()
    pre_trade_date =tsds.getPreTradeDate(tsds.formatDateTS(date))
    print('pre_trade_date:',pre_trade_date,'freq:',freq,'type:',type)
    total_arr = []
    if isMock:
        stock_arr = get_universe_day_stock_list(date=tsds.formatDateDB(pre_trade_date), freq=freq, type=type)
    else:
        stock_arr = get_universe_day_stock_list(date=date, freq=freq, type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    random.shuffle(total_arr)
    if len(total_arr) == 0:
        return
    stock_count = len(total_arr)
    t_count = 30
    if stock_count < t_count:
        t_count = stock_count
    split_list = np.array_split(total_arr, t_count)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(filter_stock_macd_gloden_mock_v2, args=(date, s, freq, type, isMock, pre_trade_date))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    # p = Pool(t_count)
    # print('split_list:', split_list)
    # process_list = []
    # for s in split_list:
    #     p.apply_async(filter_stock_macd_gloden_mock_v2, args=(date,s,freq,type,isMock,pre_trade_date))
    #     # p = Process(target=self.mainRunFreq2, args=(s,))
    #     # p.start()
    #     # p.join()
    # print('Waiting for all subprocesses done...')
    # p.close()
    # p.join()
    # print('All subprocesses done.')
def filter_stock_macd_gloden(date,codeArr,freq,type):
    try:
        print('date:',date,'code:',codeArr,'freq:',freq,'type:',type)
        eshy = ESHangYe()
        tsds = TSDataSource()
        cur_date_ts = tsds.formatDateTS(date)
        for code in codeArr:
            dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                            'D')

            macd, macdsignal, macdhist = ta.MACD(dft_day['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
            last_1_macd = round(macdhist[-1]*2,2)
            last_2_macd = round(macdhist[-2]*2,2)
            if last_2_macd < 0 and last_1_macd >=0:
                # macd_gloden_arr.append(code)
                dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500*5), cur_date_ts,
                                                freq)
                df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
                last_line = lines[-1]
                stop_loss_price = last_line['end_price']
                remove_universe_stock(code=str(code),freq=str(freq),date=str(date))
                print('GETTING GXRANK:>>>>>>>>>>>>>>>>>>>')
                # gxrank = eshy.thx_wencai_req(code)
                gxrank = 0
                current_price = dft1current['close'].values[-1]
                expect_price = last_line['start_price']
                expect_return = round((expect_price/current_price-1)*100,2)
                max_loss_rate = round((current_price/stop_loss_price-1)*100,2)
                create_stock_universe_item(code=str(code),date=str(date),freq=str(freq),type=str(type),stopLossPrice=str(stop_loss_price),gxrank=str(gxrank),expectReturn=str(expect_return),maxLossRate=str(max_loss_rate))


            close_values = dft_day['close'].values
            last_close = dft_day['close'].values[-1]
            yc_close = last_close * 1.11
            print(close_values[-1])
            close_values = np.append(close_values,yc_close)
            print(close_values[-1])
            yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(close_values, fastperiod=12, slowperiod=26, signalperiod=9)
            last_1_macd = round(yc_macdhist[-1] * 2, 2)
            last_2_macd = round(yc_macdhist[-2] * 2, 2)
            if last_2_macd < 0 and last_1_macd >= 0:
                # macd_gloden_arr.append(code)
                dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500 * 5), cur_date_ts,
                                                    freq)
                df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
                last_line = lines[-1]
                stop_loss_price = last_line['end_price']
                remove_universe_stock(code=str(code), freq=str(freq), date=str(date))
                # gxrank = eshy.thx_wencai_req(code)
                gxrank = 0
                print('GETTING GXRANK:>>>>>>>>>>>>>>>>>>>')
                current_price = dft1current['close'].values[-1]
                expect_price = last_line['start_price']
                expect_return = round((expect_price / current_price - 1) * 100, 2)
                max_loss_rate = round((current_price / stop_loss_price - 1) * 100, 2)
                create_stock_universe_item(code=str(code), date=str(date), freq=str(freq), type=str(type), stopLossPrice=str(stop_loss_price),
                                           gxrank=str(gxrank), expectReturn=str(expect_return), maxLossRate=str(max_loss_rate))
    except Exception as e:
        print(e)

def filter_macd_gloden(date,freq,type):
    eshy = ESHangYe()
    tsds = TSDataSource()
    cur_date_ts = tsds.formatDateTS(date)
    total_arr = []
    macd_gloden_arr = []
    stock_arr = get_filter_lind_list(date=date, kind='not_grow', freq=freq, type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    for code in total_arr:
        dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                        'D')

        macd, macdsignal, macdhist = ta.MACD(dft_day['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd = round(macdhist[-1]*2,2)
        last_2_macd = round(macdhist[-2]*2,2)
        if last_2_macd < 0 and last_1_macd >=0:
            macd_gloden_arr.append(code)
            dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500*5), cur_date_ts,
                                            freq)
            df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
            last_line = lines[-1]
            stop_loss_price = last_line['end_price']
            remove_universe_stock(code=code,freq=freq,date=date)
            gxrank = eshy.thx_wencai_req(code)
            current_price = dft1current['close'].values[-1]
            expect_price = last_line['start_price']
            expect_return = round((expect_price/current_price-1)*100,2)
            max_loss_rate = round((current_price/stop_loss_price-1)*100,2)

            create_stock_universe_item(code=code,date=date,freq=freq,type=type,stopLossPrice=str(stop_loss_price),gxrank=gxrank,expectReturn=str(expect_return),maxLossRate=str(max_loss_rate))


        close_values = dft_day['close'].values
        last_close = dft_day['close'].values[-1]
        yc_close = last_close * 1.03
        print(close_values[-1])
        close_values = np.append(close_values,yc_close)
        print(close_values[-1])
        yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(close_values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd = round(yc_macdhist[-1] * 2, 2)
        last_2_macd = round(yc_macdhist[-2] * 2, 2)
        if last_2_macd < 0 and last_1_macd >= 0:
            macd_gloden_arr.append(code)
            dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500 * 5), cur_date_ts,
                                                freq)
            df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
            last_line = lines[-1]
            stop_loss_price = last_line['end_price']
            remove_universe_stock(code=code, freq=freq, date=date)
            gxrank = eshy.thx_wencai_req(code)
            current_price = dft1current['close'].values[-1]
            expect_price = last_line['start_price']
            expect_return = round((expect_price / current_price - 1) * 100, 2)
            max_loss_rate = round((current_price / stop_loss_price - 1) * 100, 2)
            create_stock_universe_item(code=code, date=date, freq=freq, type=type, stopLossPrice=str(stop_loss_price),
                                       gxrank=gxrank, expectReturn=str(expect_return), maxLossRate=str(max_loss_rate))
    print(macd_gloden_arr)

def filter_macd_gloden_day(date,trade_date):
    macd_day = []
    macd_gloden_arr = filter_macd_gloden_test(date,trade_date,'D','buy3')
    for s in macd_gloden_arr:
        macd_day.append(s)
    macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '60min', 'buy3')
    for s in macd_gloden_arr:
        macd_day.append(s)
    macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '30min', 'buy3')
    for s in macd_gloden_arr:
        macd_day.append(s)
    macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '15min', 'buy3')
    for s in macd_gloden_arr:
        macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, 'D', 'buy2')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '60min', 'buy2')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '30min', 'buy2')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '15min', 'buy2')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, 'D', 'buy1')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '60min', 'buy1')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '30min', 'buy1')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)
    # macd_gloden_arr = filter_macd_gloden_test(date, trade_date, '15min', 'buy1')
    # for s in macd_gloden_arr:
    #     macd_day.append(s)

    print(macd_day)


def filter_macd_gloden_day_v5(date,isMock,pindex):
    filter_macd_gloden_multi_process_v5(date,isMock,pindex)

def filter_macd_gloden_day_v2(date,isMock):
    filter_macd_gloden_multi_process_v3(date, 'D', 'buy3',isMock)
    filter_macd_gloden_multi_process_v3(date, '60min', 'buy3',isMock)
    filter_macd_gloden_multi_process_v3(date, '30min', 'buy3',isMock)
    filter_macd_gloden_multi_process_v3(date, '15min', 'buy3',isMock)

    filter_macd_gloden_multi_process_v3(date, 'D', 'buy2',isMock)
    filter_macd_gloden_multi_process_v3(date, '60min', 'buy2',isMock)
    filter_macd_gloden_multi_process_v3(date, '30min', 'buy2',isMock)
    filter_macd_gloden_multi_process_v3(date, '15min', 'buy2',isMock)

    filter_macd_gloden_multi_process_v3(date, 'D', 'buy1',isMock)
    filter_macd_gloden_multi_process_v3(date, '60min', 'buy1',isMock)
    filter_macd_gloden_multi_process_v3(date, '30min', 'buy1',isMock)
    filter_macd_gloden_multi_process_v3(date, '15min', 'buy1',isMock)


    # try:
    #     day_stock_list = get_universe_day_stock_macd_list2(date)
    #     total_stock_arr= []
    #     for si in day_stock_list:
    #         if si.code not in total_stock_arr:
    #             total_stock_arr.append(si.code)
    #     send_qq_mail('date:'+date+' macd gloden:',str(total_stock_arr))
    # except Exception as e:
    #     print(e)
def filter_macd_death_v2(date,isMock,buy_date):
    sellArr= []
    stock_info_list = get_universe_day_stock_macd_list2(buy_date)
    for si in stock_info_list:
        code = si.code
        shouldSell = filter_stock_macd_death_mock_v2(date,code,isMock)
        if shouldSell:
            sellArr.append(code)
    print(sellArr)
    return  sellArr
def filter_macd_gloden_test(date,tradedate,freq,type):
    eshy = ESHangYe()
    tsds = TSDataSource()
    cur_date_ts = tsds.formatDateTS(date)
    trade_date_ts = tsds.formatDateTS(tradedate)
    total_arr = []
    macd_gloden_arr = []
    stock_arr = get_filter_lind_list(date=date, kind='not_grow', freq=freq, type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    # total_arr=['300553.sz']
    for code in total_arr:
        dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                        'D')
        t_dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(trade_date_ts, 500), trade_date_ts,
                                        'D')
        close_values = dft_day['close'].values
        last_open = t_dft_day['open'].values[-1]
        yc_close = last_open
        print(close_values[-1])
        close_values = np.append(close_values,yc_close)
        print(close_values[-1])
        yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(close_values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd = yc_macdhist[-1] #round(yc_macdhist[-1] * 2, 2)
        last_2_macd = yc_macdhist[-2] #round(yc_macdhist[-2] * 2, 2)
        print('last_1_macd:',last_1_macd,'last_2_macd:',last_2_macd)
        if last_2_macd < 0 and last_1_macd >= 0:
            macd_gloden_arr.append(code)
            # dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500 * 5), cur_date_ts,
            #                                     freq)
            # df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
            # last_line = lines[-1]
            # stop_loss_price = last_line['end_price']
            # remove_universe_stock(code=code, freq=freq, date=date)
            # gxrank = eshy.thx_wencai_req(code)
            # current_price = dft1current['close'].values[-1]
            # expect_price = last_line['start_price']
            # expect_return = round((expect_price / current_price - 1) * 100, 2)
            # max_loss_rate = round((current_price / stop_loss_price - 1) * 100, 2)
            # create_stock_universe_item(code=code, date=date, freq=freq, type=type, stopLossPrice=str(stop_loss_price),
            #                            gxrank=gxrank, expectReturn=str(expect_return), maxLossRate=str(max_loss_rate))
    print(macd_gloden_arr)
    return macd_gloden_arr
# def get_date_next_trade_date(date):


def filter_stock_macd_gloden_mock_v5(date,codeArr,isMock,pre_trade_date):
    macd_gloden_arr = []
    try:
        eshy = ESHangYe()
        tsds = TSDataSource()
        if isMock:
            # pre_trade_date = tsds.getPreTradeDate(tsds.formatDateTS(date))
            # print(pre_trade_date)
            cur_date_ts = pre_trade_date
            trade_date_ts = tsds.formatDateTS(date)
        else:
            cur_date_ts = tsds.formatDateTS(date)
            trade_date_ts = tsds.formatDateTS(date)

        for codeinfo in codeArr:
            code = codeinfo['code']
            freq = codeinfo['freq']
            type = codeinfo['type']
            is_1min_macd_up = False
            dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                            'D')
            day_close_values = dft_day['close'].values
            if isMock:
                # t_dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(trade_date_ts, 500), trade_date_ts,
                #                               'D')
                # last_open = t_dft_day['open'].values[-1]

                df_1_min = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 15), cur_date_ts,
                                                 '1min')
                min_yc_macd, min_yc_macdsignal, min_yc_macdhist = ta.MACD(df_1_min['close'].values, fastperiod=12,
                                                                          slowperiod=26,
                                                                          signalperiod=9)
                current_df_1_min = tsds.getStockInfoFreq(code,cur_date_ts, trade_date_ts,
                                                 '1min')
                current_df_1_min.drop(current_df_1_min.head(1).index,inplace=True)
                last_open = current_df_1_min['open'].values[0]
                last_close = current_df_1_min['close'].values[0]
                print('last_open:',last_open,'last_close:',last_close)
                current_df_1_min = pd.concat([df_1_min,current_df_1_min.head(1)],ignore_index=True)
                # buy_sell(code=code,date=tsds.formatDateDB(pre_trade_date),dft=current_df_1_min,freq='1min')
                print('current_df_1_min',current_df_1_min)
                c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_df_1_min['close'].values,
                                                                                fastperiod=12,
                                                                                slowperiod=26,
                                                                                signalperiod=9)
                is_1min_macd_up = c_min_yc_macdhist[-1] > min_yc_macdhist[-1] and round(c_min_yc_macdhist[-1]*2,2)>=0
                # print(current_df_1_min)
                print('code:',code,'is_1min_macd_up:',is_1min_macd_up)
            else:
                real_k_df = eshy.get_code_k_line(code,'1min')
                df_1_min = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 15), cur_date_ts,
                                                 '1min')
                min_yc_macd, min_yc_macdsignal, min_yc_macdhist = ta.MACD(df_1_min['close'].values, fastperiod=12,
                                                                          slowperiod=26,
                                                                          signalperiod=9)
                if len(real_k_df) > 0:
                    real_k_df = real_k_df.head(1)
                    current_df_1_min = pd.concat([df_1_min,real_k_df],ignore_index=True)
                    c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_df_1_min['close'].values, fastperiod=12,
                                                                              slowperiod=26,
                                                                              signalperiod=9)
                    is_1min_macd_up = c_min_yc_macdhist[-1] > min_yc_macdhist[-1] and round(c_min_yc_macdhist[-1]*2,2)>=0
                    print(current_df_1_min)

                    print(real_k_df)
                    last_open = real_k_df['open'].values[0]
                    last_close = real_k_df['close'].values[0]
                    print('code:', code, 'is_1min_macd_up:', is_1min_macd_up,'current macd:',round(c_min_yc_macdhist[-1] * 2, 3),'last_macd:',round(min_yc_macdhist[-1] * 2, 3))
                else:
                    close_values_1min = df_1_min['close'].values
                    last_open = eshy.getCurrentPrice(code)
                    last_close = eshy.getCurrentPrice(code)
                    current_close_values_1min = np.append(close_values_1min,last_close)#close_values_1min.append(last_close)
                    c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_close_values_1min,
                                                                                    fastperiod=12,
                                                                                    slowperiod=26,
                                                                                    signalperiod=9)
                    is_1min_macd_up = c_min_yc_macdhist[-1] > min_yc_macdhist[-1] and round(c_min_yc_macdhist[-1] * 2,
                                                                                             2) >= 0
            print('last_open:',last_open)
            print('last_close:', last_close)
            yc_close = last_close
            print(day_close_values[-1])
            new_day_close_values = np.append(day_close_values, yc_close)
            print(new_day_close_values[-1])
            yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(new_day_close_values, fastperiod=12, slowperiod=26, signalperiod=9)
            last_1_macd =  round(yc_macdhist[-1] * 2, 2)
            last_2_macd =  round(yc_macdhist[-2] * 2, 2)
            print('last_1_macd:', last_1_macd, 'last_2_macd:', last_2_macd)
            date_db = date
            if isMock:
                date_db = tsds.formatDateDB(pre_trade_date)
            # price_up_con = last_close>=last_open
            if last_2_macd <= 0 and last_1_macd >= 0 and is_1min_macd_up:
            # if last_2_macd <= 0 and last_1_macd > 0:
                macd_gloden_arr.append(code)
                remove_universe_macd_stock(code=str(code), freq=str(freq), date=str(date_db))
                cur_return = (yc_close / day_close_values[-1] - 1) * 100
                universe_stock_info_arr = get_signal_universe_stock_info(code=str(code),freq=str(freq),date=str(date_db))
                for si in universe_stock_info_arr:
                    print('cur_return:', cur_return)
                    print('expect_return:', float(si.expectReturn))
                    if cur_return + 3 > float(si.expectReturn):
                        continue
                    create_stock_macd_universe_item(code=str(si.code), date=str(date_db), freq=str(si.freq), type=str(si.type),
                                                    stopLossPrice=str(si.stopLossPrice),
                                                    gxrank=str(si.gxrank), expectReturn=str(si.expectReturn),
                                                    maxLossRate=str(si.maxLossRate), isMock=str(isMock))


    except Exception as e:
        print(e)
    print(macd_gloden_arr)
    return macd_gloden_arr
def filter_stock_macd_gloden_mock_v2(date,codeArr,freq,type,isMock,pre_trade_date):
    macd_gloden_arr = []
    try:
        print('date:',date,'code:',codeArr,'freq:',freq,'type:',type)
        eshy = ESHangYe()
        tsds = TSDataSource()
        if isMock:
            # pre_trade_date = tsds.getPreTradeDate(tsds.formatDateTS(date))
            # print(pre_trade_date)
            cur_date_ts = pre_trade_date
            trade_date_ts = tsds.formatDateTS(date)
        else:
            cur_date_ts = tsds.formatDateTS(date)
            trade_date_ts = tsds.formatDateTS(date)

        for code in codeArr:
            is_1min_macd_up = False
            dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                            'D')
            day_close_values = dft_day['close'].values
            if isMock:
                # t_dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(trade_date_ts, 500), trade_date_ts,
                #                               'D')
                # last_open = t_dft_day['open'].values[-1]

                df_1_min = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 15), cur_date_ts,
                                                 '1min')
                min_yc_macd, min_yc_macdsignal, min_yc_macdhist = ta.MACD(df_1_min['close'].values, fastperiod=12,
                                                                          slowperiod=26,
                                                                          signalperiod=9)
                current_df_1_min = tsds.getStockInfoFreq(code,cur_date_ts, trade_date_ts,
                                                 '1min')
                current_df_1_min.drop(current_df_1_min.head(1).index,inplace=True)
                last_open = current_df_1_min['open'].values[0]
                last_close = current_df_1_min['close'].values[0]
                print('last_open:',last_open,'last_close:',last_close)
                current_df_1_min = pd.concat([df_1_min,current_df_1_min.head(1)],ignore_index=True)
                print('current_df_1_min',current_df_1_min)
                c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_df_1_min['close'].values,
                                                                                fastperiod=12,
                                                                                slowperiod=26,
                                                                                signalperiod=9)
                is_1min_macd_up = c_min_yc_macdhist[-1] > min_yc_macdhist[-1] and round(c_min_yc_macdhist[-1]*2,2)>=0
                # print(current_df_1_min)
                print('code:',code,'is_1min_macd_up:',is_1min_macd_up)
            else:
                real_k_df = eshy.get_code_k_line(code,'1min')
                df_1_min = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 15), cur_date_ts,
                                                 '1min')
                min_yc_macd, min_yc_macdsignal, min_yc_macdhist = ta.MACD(df_1_min['close'].values, fastperiod=12,
                                                                          slowperiod=26,
                                                                          signalperiod=9)
                if len(real_k_df) > 0:
                    real_k_df = real_k_df.head(1)
                    current_df_1_min = pd.concat([df_1_min,real_k_df],ignore_index=True)
                    c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_df_1_min['close'].values, fastperiod=12,
                                                                              slowperiod=26,
                                                                              signalperiod=9)
                    is_1min_macd_up = c_min_yc_macdhist[-1] > min_yc_macdhist[-1] and round(c_min_yc_macdhist[-1]*2,2)>=0
                    print(current_df_1_min)

                    print(real_k_df)
                    last_open = real_k_df['open'].values[0]
                    last_close = real_k_df['close'].values[0]
                    print('code:', code, 'is_1min_macd_up:', is_1min_macd_up,'current macd:',round(c_min_yc_macdhist[-1] * 2, 3),'last_macd:',round(min_yc_macdhist[-1] * 2, 3))
                else:
                    close_values_1min = df_1_min['close'].values
                    last_open = eshy.getCurrentPrice(code)
                    last_close = eshy.getCurrentPrice(code)
                    current_close_values_1min = np.append(close_values_1min,last_close)#close_values_1min.append(last_close)
                    c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_close_values_1min,
                                                                                    fastperiod=12,
                                                                                    slowperiod=26,
                                                                                    signalperiod=9)
                    is_1min_macd_up = c_min_yc_macdhist[-1] > min_yc_macdhist[-1] and round(c_min_yc_macdhist[-1] * 2,
                                                                                             2) >= 0
            print('last_open:',last_open)
            print('last_close:', last_close)
            yc_close = last_close
            print(day_close_values[-1])
            cur_return = (yc_close / day_close_values[-1] -1) * 100
            print('cur_return:',cur_return)
            new_day_close_values = np.append(day_close_values, yc_close)
            print(new_day_close_values[-1])
            yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(new_day_close_values, fastperiod=12, slowperiod=26, signalperiod=9)
            last_1_macd =  round(yc_macdhist[-1] * 2, 2)
            last_2_macd =  round(yc_macdhist[-2] * 2, 2)
            print('last_1_macd:', last_1_macd, 'last_2_macd:', last_2_macd)
            date_db = date
            if isMock:
                date_db = tsds.formatDateDB(pre_trade_date)
            # price_up_con = last_close>=last_open
            if last_2_macd <= 0 and last_1_macd > 0 and is_1min_macd_up:
                macd_gloden_arr.append(code)
                remove_universe_macd_stock(code=str(code), freq=str(freq), date=str(date_db))
                universe_stock_info_arr = get_signal_universe_stock_info(code=str(code),freq=str(freq),date=str(date_db))
                if cur_return+3>=float(si.expectReturn):
                    continue
                for si in universe_stock_info_arr:
                    create_stock_macd_universe_item(code=str(si.code), date=str(date_db), freq=str(si.freq), type=str(si.type),
                                                    stopLossPrice=str(si.stopLossPrice),
                                                    gxrank=str(si.gxrank), expectReturn=str(si.expectReturn),
                                                    maxLossRate=str(si.maxLossRate), isMock=str(isMock))


    except Exception as e:
        print(e)
    print(macd_gloden_arr)
    return macd_gloden_arr

def is_stock_macd_death(date,code):
    return filter_stock_macd_death_mock_v2(date,code,False)


def filter_stock_macd_death_mock_v2(date,code,isMock):
    isStockMACDDeath = False
    try:
        print('date:',date,'code:',code)
        eshy = ESHangYe()
        tsds = TSDataSource()
        pre_trade_date = tsds.getPreTradeDate(tsds.formatDateTS(date))
        print(pre_trade_date)
        if isMock:
            cur_date_ts = pre_trade_date
            trade_date_ts = tsds.formatDateTS(date)
        else:
            cur_date_ts = tsds.formatDateTS(date)
            trade_date_ts = tsds.formatDateTS(date)

        dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                        'D')
        day_close_values = dft_day['close'].values
        df_1_min = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 15), cur_date_ts,
                                         '1min')
        min_yc_macd, min_yc_macdsignal, min_yc_macdhist = ta.MACD(df_1_min['close'].values, fastperiod=12,
                                                                  slowperiod=26,

                                                                  signalperiod=9)
        if isMock:
            t_dft_day = tsds.getStockInfoFreq(code, cur_date_ts, trade_date_ts,
                                          '1min')
            t_dft_day.drop(t_dft_day.head(1).index, inplace=True)

            last_open = t_dft_day['open'].values[0]
            last_close = t_dft_day['close'].values[0]
            last_low = t_dft_day['low'].values[0]
            print('last_open:', last_open, 'last_close:', last_close)
            current_df_1_min = pd.concat([df_1_min, t_dft_day.head(1)], ignore_index=True)
            print('current_df_1_min', current_df_1_min)
            c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_df_1_min['close'].values,
                                                                            fastperiod=12,
                                                                            slowperiod=26,
                                                                            signalperiod=9)
            print('last_1min_macd_1:',round(c_min_yc_macdhist[-1]*2,2),'last_1_min_macd_2:',round(min_yc_macdhist[-1]*2,2))
            is_1min_macd_down = c_min_yc_macdhist[-1] < min_yc_macdhist[-1] and c_min_yc_macdhist[-1] < 0

        else:
            real_k_df = eshy.get_code_k_line(code, '1min')
            if len(real_k_df) > 0:
                real_k_df = real_k_df.head(1)
                current_df_1_min = pd.concat([df_1_min, real_k_df], ignore_index=True)
                c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_df_1_min['close'].values,
                                                                                fastperiod=12,
                                                                                slowperiod=26,
                                                                                signalperiod=9)
                print('last_1min_macd_1:',round(c_min_yc_macdhist[-1]*2,2),'last_1_min_macd_2:',round(min_yc_macdhist[-1]*2,2))
                is_1min_macd_down = c_min_yc_macdhist[-1] < min_yc_macdhist[-1] and c_min_yc_macdhist[-1] < 0
                last_low = real_k_df['low'].values[0]
                last_close = real_k_df['close'].values[0]
            else:
                last_close = eshy.getCurrentPrice(code)
                last_low = eshy.getCurrentPrice(code)
                close_values_1min = df_1_min['close'].values
                current_close_values_1min = np.append(close_values_1min,last_close)#close_values_1min.append(last_close)
                c_min_yc_macd, c_min_yc_macdsignal, c_min_yc_macdhist = ta.MACD(current_close_values_1min,
                                                                                fastperiod=12,
                                                                                slowperiod=26,
                                                                                signalperiod=9)
                print('last_1min_macd_1:',round(c_min_yc_macdhist[-1]*2,2),'last_1_min_macd_2:',round(min_yc_macdhist[-1]*2,2))
                is_1min_macd_down = c_min_yc_macdhist[-1] < min_yc_macdhist[-1] and c_min_yc_macdhist[-1] < 0
        yc_close = last_low
        new_day_close_values = np.append(day_close_values, yc_close)
        yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(new_day_close_values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd =  round(yc_macdhist[-1] * 2, 2)
        last_2_macd =  round(yc_macdhist[-2] * 2, 2)
        print('last_1_macd:', last_1_macd, 'last_2_macd:', last_2_macd)
        if last_1_macd - last_2_macd < 0 or is_1min_macd_down:
            isStockMACDDeath = True
    except Exception as e:
        print(e)
    print('code:',code,'stockMACDDeath:',isStockMACDDeath)
    return isStockMACDDeath

def filter_macd_death_test(date,tradedate,freq,type):
    eshy = ESHangYe()
    tsds = TSDataSource()
    cur_date_ts = tsds.formatDateTS(date)
    trade_date_ts = tsds.formatDateTS(tradedate)
    total_arr = []
    macd_gloden_arr = []
    stock_arr = get_filter_lind_list(date=date, kind='not_grow', freq=freq, type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    total_arr=['002339.sz']
    for code in total_arr:
        dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                        'D')
        t_dft_day = tsds.getStockInfoFreq(code, cur_date_ts, trade_date_ts,
                                        '1min')
        print(t_dft_day)
        close_values = dft_day['close'].values
        last_open = t_dft_day['low'].values[1]
        last_signal_info ={}
        last_signal_info['low'] = t_dft_day['low'].values[1]
        last_signal_info['open'] = t_dft_day['open'].values[1]
        last_signal_info['high'] = t_dft_day['high'].values[1]
        last_signal_info['close'] = t_dft_day['close'].values[1]
        print(last_signal_info)
        yc_close = last_open
        print(close_values[-1])
        close_values = np.append(close_values,yc_close)
        print(close_values[-1])
        yc_macd, yc_macdsignal, yc_macdhist = ta.MACD(close_values, fastperiod=12, slowperiod=26, signalperiod=9)
        last_1_macd = yc_macdhist[-1]
        last_2_macd = yc_macdhist[-2]
        print('last_1_macd:',last_1_macd,'last_2_macd:',last_2_macd)
        print('last_1_macd < last_2_macd:',last_1_macd < last_2_macd)
        if last_1_macd <= 0 and last_2_macd >=0:
            print('death:')
        # if last_2_macd <= 0 and last_1_macd >= 0:
        #     macd_gloden_arr.append(code)
        #     dft1current = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500 * 5), cur_date_ts,
        #                                         freq)
        #     df1, lines, pro_a, trails = buy_sell(code=code, date=date, dft=dft1current, freq=freq)
        #     last_line = lines[-1]
        #     stop_loss_price = last_line['end_price']
        #     remove_universe_stock(code=code, freq=freq, date=date)
        #     gxrank = eshy.thx_wencai_req(code)
        #     current_price = dft1current['close'].values[-1]
        #     expect_price = last_line['start_price']
        #     expect_return = round((expect_price / current_price - 1) * 100, 2)
        #     max_loss_rate = round((current_price / stop_loss_price - 1) * 100, 2)
        #     create_stock_universe_item(code=code, date=date, freq=freq, type=type, stopLossPrice=str(stop_loss_price),
        #                                gxrank=gxrank, expectReturn=str(expect_return), maxLossRate=str(max_loss_rate))
    print(macd_gloden_arr)
def filter_stocks_rise(date,freq,type):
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
        stock_arr = get_filter_lind_list2(date=date,kind='not_grow')
        for s in stock_arr:
            if s.code not in total_arr:
                total_arr.append(s.code)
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

def filter_stocks_rise_test(date,freq,type):
    tsds = TSDataSource()
    curDate = tsds.getCurrentDate()

    if True:
        total_arr = []
        stock_arr = ['002467.SZ', '002845.SZ', '603016.SH', '600800.SH', '603016.SH', '002358.SZ', '601678.SH', '600052.SH', '600800.SH', '000046.SZ', '600466.SH', '000615.SZ', '000971.SZ', '603429.SH', '000596.SZ', '002524.SZ', '603056.SH', '002377.SZ', '000564.SZ', '002317.SZ', '600052.SH', '600563.SH', '002317.SZ', '603056.SH', '603429.SH', '603056.SH', '601933.SH', '002317.SZ']
        for s in stock_arr:
            if s not in total_arr:
                total_arr.append(s)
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


def filter_stocks_gx_rank(date,freq,type,kind):
    tsds = TSDataSource()
    curDate = tsds.getCurrentDate()

    if True:
        total_arr = []
        stock_arr = get_filter_lind_list(date=date, kind=kind, freq=freq,type=type)
        for s in stock_arr:
            if s.code not in total_arr:
                total_arr.append(s.code)
        es_hy = ESHangYe()
        stock_gx_dict = {}
        for code in total_arr:
            gx_rank = es_hy.thx_wencai_req(code)
            stock_gx_dict[code] = int(gx_rank)
            time.sleep(3)
        sort_lists = sorted(stock_gx_dict.items(), key=lambda e: e[1], reverse=True)
        print('sort_lists:', sort_lists)
    else:
        print('1')

def cal_stock_should_sell_top_mountain(code,buy_date,cur_date,isRealTime,cal_freq):
    should_sell = False
    tsds = TSDataSource()
    cur_date_ts = tsds.formatDateTS(cur_date)
    dft2 = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500*2), cur_date_ts, cal_freq)
    dft_cur = dft2
    df1_cur, lines_cur, pro_a_cur, trails_cur = buy_sell(code=code, date=cur_date, dft=dft_cur, freq=cal_freq)
    if len(pro_a_cur) <3:
        return should_sell
    pro_1 = eval(pro_a_cur[-3])
    pro_2 = eval(pro_a_cur[-2])
    pro_3 = eval(pro_a_cur[-1])
    con1 = float(pro_1['zg']) < float(pro_2['zg']) and float(pro_3['zg']) < float(pro_2['zg'])
    con2 = float(pro_1['zd']) < float(pro_2['zd']) and float(pro_3['zd']) < float(pro_2['zd'])
    should_sell = con1 and con2
    print('con1:',con1,'con2:',con2)
    return should_sell

def cal_stock_should_sell_trader_10(code,calDate):
    print('processing code:',code)
    shouldSell = False
    #查找buydate
    cursor = get_hold_stock_type(code=code)
    buyDate = ''
    for c in cursor:
        buyDate = c.buyDate
        break
    print('buyDate:',buyDate)
    if buyDate == '':
        return shouldSell
    #查找freq
    cursor2 = get_signal_universe_stock_info2(code=code,date=buyDate)
    buyFreq = ''
    for c2 in cursor2:
        buyFreq = c2.freq
        break
    if buyFreq == '':
        return shouldSell
    ss,r,c = cal_stock_should_sell(code=code,buy_date=buyDate,cur_date=calDate,isRealTime=False,TARGET_FREQ=buyFreq)
    print('ss:',ss,'r:',r,'c:',c)
    shouldSell = ss
    return shouldSell

def cal_stock_should_sell_trader_11(code,calDate):
    print('processing code:',code)
    shouldSell = False
    buy_list = w_cl_zs_fx(code=code,date=calDate,freq='1min')
    con1 = False
    buyType = ''
    for bl in buy_list:
        buyType = bl['subType']
        if buyType == 'seg_buy':
            continue
        con1 = buyType == 'sell1' or buyType == 'sell2' or buyType == 'sell3'
        if con1:
            shouldSell = True
    return shouldSell



def cal_stock_should_sell(code,buy_date,cur_date,isRealTime,TARGET_FREQ):
    eshy = ESHangYe()
    should_sell = False
    trade_return = 0
    sell_code = 0
    tsds = TSDataSource()
    buy_date_ts = tsds.formatDateTS(buy_date)
    dft_buy = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(buy_date_ts, 500*2), buy_date_ts,TARGET_FREQ)
    df1_buy, lines_buy, pro_a_buy, trails_buy = buy_sell(code=code, date=buy_date, dft=dft_buy, freq=TARGET_FREQ)

    cur_date_ts = tsds.formatDateTS(cur_date)
    dft2 = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500*2), cur_date_ts, TARGET_FREQ)
    if isRealTime:
        df1 = eshy.get_code_k_line(code, TARGET_FREQ)
        dft_cur = dft2.append(df1, ignore_index=True)
    else:
        dft_cur = dft2
    # print(dft_cur)
    df1_cur, lines_cur, pro_a_cur, trails_cur = buy_sell(code=code, date=cur_date, dft=dft_cur, freq=TARGET_FREQ)

    buy_last_line = lines_buy[-1]
    buy_last_line_con = buy_last_line['start_price'] > buy_last_line['end_price']
    cur_last_line = lines_cur[-1]
    cur_last_line_con = cur_last_line['start_price'] < cur_last_line['end_price']

    cur_last_pro = eval(pro_a_cur[-1])
    cur_pro_dd = float(cur_last_pro['dd'])


    buy_price = dft_buy['close'].values[-1]
    cur_price = dft_cur['close'].values[-1]
    hold_return = (cur_price/buy_price -1) * 100
    print('code:',code,'buy_price:',buy_price,'cur_price',cur_price,'hold_return:',hold_return)

    dft_day = tsds.getStockInfoFreq(code, tsds.getStartByEdate2(cur_date_ts, 500), cur_date_ts,
                                    'D')
    macd, macdsignal, macdhist = ta.MACD(dft_day['close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
    # if macdhist[-1] < 0:
    #     should_sell = True
    #     trade_return  = hold_return
    #     sell_code = 222

    if buy_last_line_con and cur_last_line_con:
        should_sell = True
        trade_return = hold_return
        sell_code = 111

    if dft_cur['close'].values[-1] * 0.998 < buy_last_line['end_price']:
        should_sell = True
        trade_return = hold_return
        sell_code = 222

    return should_sell,trade_return,sell_code
def check_shoud_sell(stock_dict_arr):
    tsds = TSDataSource()
    cur_date = tsds.getCurrentDate()
    sell_info_dict = {}
    for stock_dict in stock_dict_arr:
        should_sell, trade_return, sell_code = cal_stock_should_sell(stock_dict['code'], stock_dict['buyDate'], cur_date,True, stock_dict['freq'])
        print(stock_dict['code'],'shouldSell',should_sell)
        if should_sell:
            sell_info_dict[stock_dict['code']] = should_sell
    print(sell_info_dict)
    return sell_info_dict
def get_holding():
    stock_dict_arr = []
    stock_dict = {}
    stock_dict['code'] = '002528.SZ'
    stock_dict['buyDate'] = '2023-03-01'
    stock_dict['freq'] = '60min'
    stock_dict_arr.append(stock_dict)

    #buy1
    stock_dict = {}
    stock_dict['code'] = '600152.SH'
    stock_dict['buyDate'] = '2023-02-13'
    stock_dict['freq'] = '60min'
    stock_dict_arr.append(stock_dict)

    #buy3
    stock_dict = {}
    stock_dict['code'] = '600785.SH'
    stock_dict['buyDate'] = '2023-03-05'
    stock_dict['freq'] = 'D'
    stock_dict_arr.append(stock_dict)

    # stock_dict = {}
    # stock_dict['code'] = '002728.SZ'
    # stock_dict['buyDate'] = '2023-02-03'
    # stock_dict['freq'] = '60min'
    # stock_dict_arr.append(stock_dict)

    print(stock_dict_arr)
    return stock_dict_arr

def recommend_dialy_stock(date,freq,type):
    recommend_code_arr = []
    stockcursor = get_universe_day_stock_list(date=date, freq=freq, type=type)
    for s in stockcursor:
        try:
            stock_dict = {}
            # market_value,tor_rate = self.eshangye.get_stock_cal_info(s.code)
            rank = int(s.gxrank)
            expectReturn = float(s.expectReturn)
            maxLossRate = float(s.maxLossRate)
            print('expectReturn:', expectReturn, 'maxLossRate:', maxLossRate)
            con1 = rank < 1000
            con2 = expectReturn >= 20
            con3 = maxLossRate < expectReturn
            condidate_stock_con = con1 and con2 and con3
            if condidate_stock_con:
                stock_dict['股票代码:'] = s.code
                stock_dict['股性排名:'] = int(s.gxrank)
                stock_dict['期望收益:'] = expectReturn
                stock_dict['最大亏损:'] = maxLossRate
                recommend_code_arr.append(stock_dict)
        except Exception as e:
            print(e)
    print(recommend_code_arr)
    return recommend_code_arr

def filter_stock_to_txt(date,kind,freq,type):
    total_arr = []
    stock_arr  = get_filter_lind_list(date=date,kind=kind,freq=freq,type=type)
    for s in stock_arr:
        if s.code not in total_arr:
            total_arr.append(s.code)
    file_path = 'D:\selected_stocks\\' + date +'_'+freq+'_'+type+'_'+kind+ '.txt'
    f = open(file_path, 'w')
    for r in total_arr:
        f.write(r)
        f.write('\n')
    f.close()

def cal_obv(stock,date):
    tsds = TSDataSource()
    date_ts = tsds.formatDateTS(date)
    df = tsds.getStockInfoFreq(code=stock,startDate=tsds.getStartByEdate2(date_ts,500),endDate=date_ts,freq='D')
    print(df)
    volume_pct_change = df['amount'].pct_change().fillna(0) > 0.1
    print(volume_pct_change)
    # print(obv_arr)

def test_1():
    tsds =  TSDataSource()
    codearr = tsds.getTradeDate('20230301','20230403')
    for c in codearr:
        date = tsds.formatDateDB(c)
        filter_macd_gloden_day_v2(date, True)
def update_stock_universe_gx(date):
    eshy = ESHangYe()
    stock_list_arr = get_universe_day_stock_list2(date)
    for us in stock_list_arr:
        try:
            gxrank = eshy.thx_wencai_req(us.code)
            update_universe_stock(us.id,gxrank)
        except Exception as e:
            print(e)
            update_universe_stock(us.id, 10000)


def copy_to_txt(date):
    filter_stock_to_txt(date, 'not_grow', '60min', 'buy3')
    filter_stock_to_txt(date, 'not_grow', '30min', 'buy3')
if __name__ == '__main__': 
    pd.set_option('display.max_rows', 12500)
    pd.set_option('display.max_columns', 12500)
    # update_stock_universe_gx('2023-04-25')
    # test_1()
    # for i in range(0,5):
    #     filter_macd_gloden_day_v5('2023-04-17',True,4)
    # filter_macd_death_v2('2023-03-23',True,'2023-03-20')
    # filter_stock_macd_gloden_mock_v2('2023-03-20',['603501.SH'],'60min','buy3',False,'2023-03-17')
    filter_stocks_rise('2023-11-14','30min','buy3')
    # filter_stock_macd_death_mock_v2('2023-03-23','605133.SH',False)
    # cal_obv('002518.SZ','2022-03-27')
    # filter_stock_macd_gloden_mock_v2('2023-04-06',['002108.SZ'],'D','buy3',True,'20230404')
    # cal_stock_should_sell_top_mountain('002868.SZ','2023-03-14','2023-03-15',False,'1min')
    # filter_macd_gloden_day_v5('2023-04-11',False,0)
    # code_dict = {}
    # code_dict['code'] = '000615.SZ'
    # code_dict['freq'] = '60min'
    # code_dict['type'] = 'buy1'
    # filter_stock_macd_gloden_mock_v5('2023-05-24',[code_dict],False,'2023-05-23')