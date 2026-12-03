import numpy as np

import random
from multiprocessing import Pool

import numpy as np
import pandas as pd

from db.basic.DayRecordModel import get_day_record_freq_subtype
from db.basic.TransferUniverseModel import *
from ts_data_source import TSDataSource
from ts_hx_finder_c1 import buy_sell
from db.basic.TransferUniverseInfoModel import create_transfer_date
from db.basic.TransferUniverseInfoModel import get_transfer_date
from db.basic.TransferUniverseModel import get_filter_lind_list as get_transfer_stock_list
from db.basic.TransferUniverseModel import get_filter_lind_list2 as get_transfer_stock_list2
from db.basic.TransferUniverseModel import get_filter_lind_list3 as get_transfer_stock_list3

from push.push_mail import send_qq_mail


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
        create_filter_kind_stock(code=str(code),date=str(date),filter_kind_date=str(tsds.formatDateDB(filterKindDate)),freq=str(freq),type=str(type),kind=str('not_grow'),info=str(''))
    elif last_line['start_time'] == new_last_line_2['start_time']:
        create_filter_kind_stock(code=str(code),date=str(date),filter_kind_date=str(tsds.formatDateDB(filterKindDate)),freq=str(freq),type=str(type),kind=str('growing'),info=str(''))
    else:
        create_filter_kind_stock(code=str(code),date=str(date),filter_kind_date=str(tsds.formatDateDB(filterKindDate)),freq=str(freq),type=str(type),kind=str('growed'),info=str(''))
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
                if not is_dict_in_list(stock_info_dict,all_stocks_list):
                    all_stocks_list.append(stock_info_dict)
        print('date:', date, 'stocks:', stock_code_list)
    print(all_stocks_list)
    random.shuffle(all_stocks_list)
    t_count = 30
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    # all_stocks_list = all_stocks_list[0:29]
    split_list = np.array_split(all_stocks_list, t_count)
    print('split_list:', split_list)
    push_process_mes('START PROCESSING:::', filterDate + '-' + freq + '-' + type)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(download_filter_kind_stock_multi_process_v2, args=(s, filterDate, freq, type,))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    push_process_mes('END PROCESSING:::', filterDate + '-' + freq + '-' + type)

def check_filter_stocks_multi_process_v2(filterDate,filterRangeCount,freq,type):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDateCount(filterDate, filterRangeCount)
    if len(dateArr) == 0:
        return 1
    all_stocks_list = []
    un_filter_stock_list = []
    filter_stock_list = []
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
                if not is_dict_in_list(stock_info_dict,all_stocks_list):
                    all_stocks_list.append(stock_info_dict)
        print('date:', date, 'stocks:', stock_code_list)
    print(all_stocks_list)
    filtered_c_list = get_filter_lind_list3(date=tsds.formatDateDB(filterDate))
    for cl in filtered_c_list:
        stock_info_dict = {}
        stock_info_dict['code'] = cl.code
        stock_info_dict['date'] = cl.date
        stock_info_dict['freq'] = cl.freq
        stock_info_dict['type'] = cl.type
        if not is_dict_in_list(stock_info_dict,filter_stock_list):
            filter_stock_list.append(stock_info_dict)
    ## 开始检查未过滤的股票
    for sd in all_stocks_list:
        if not is_dict_in_list(sd,filter_stock_list):
            un_filter_stock_list.append(sd)
    push_process_mes('MISSED STOCKS SIZE:::', 'total:'+str(len(un_filter_stock_list)))
    if len(un_filter_stock_list) == 0:
        return len(un_filter_stock_list)
    random.shuffle(un_filter_stock_list)
    t_count = 30
    if filterRangeCount < t_count:
        t_count = filterRangeCount
    # all_stocks_list = all_stocks_list[0:29]
    split_list = np.array_split(un_filter_stock_list, t_count)
    print('split_list:', split_list)
    push_process_mes('START UN_FILTER PROCESSING:::', filterDate + '-' + freq + '-' + type)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(download_filter_kind_stock_multi_process_v2, args=(s, filterDate, freq, type,))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    push_process_mes('END UN_FILTER PROCESSING:::', filterDate + '-' + freq + '-' + type)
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


def filter_stocks_multi_process_with_transfer_stock_v1(filterDate,transDate,filterRangeCount,freq,type):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDateCount(filterDate, filterRangeCount)
    print(dateArr)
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
                if not is_dict_in_list(stock_info_dict,all_stocks_list):
                    all_stocks_list.append(stock_info_dict)
        print('date:', date, 'stocks:', stock_code_list)
    print(all_stocks_list)

    filtered_stocks = []
    if type == 'seg_buy':
        filtered_list = get_transfer_stock_list2(date=tsds.formatDateDB(filterDate), kind='not_grow')
        for fs in filtered_list:
            if fs.code not in filtered_stocks:
                filtered_stocks.append(fs.code)

    transfer_list = get_transfer_stock_list(date=tsds.formatDateDB(transDate),kind='not_grow',freq=freq,type=type)
    for tl in transfer_list:
        stock_info_dict = {}
        stock_info_dict['code'] = tl.code
        stock_info_dict['date'] = tl.date
        stock_info_dict['freq'] = freq
        stock_info_dict['type'] = type
        if not is_dict_in_list(stock_info_dict, all_stocks_list):
            if type == 'seg_buy' and tl.code in filtered_stocks:
                continue
            all_stocks_list.append(stock_info_dict)
    random.shuffle(all_stocks_list)
    t_count = 30
    if len(all_stocks_list) < t_count:
        t_count = filterRangeCount
    # all_stocks_list = all_stocks_list[0:29]
    print('t_count:',t_count)
    split_list = np.array_split(all_stocks_list, t_count)
    print('split_list:', split_list)
    push_process_mes('START PROCESSING:::',filterDate+'-'+freq+'-'+type)
    with Pool(t_count) as p:
        print('split_list:', split_list)
        process_list = []
        for s in split_list:
            p.apply_async(download_filter_kind_stock_multi_process_v2, args=(s, filterDate, freq, type,))
        print('等待所有子进程完成...')
        p.close()
        p.join()
    print('所有子进程已完成.')
    push_process_mes('END PROCESSING:::', filterDate + '-' + freq + '-' + type)
def push_process_mes(title,message):
    send_qq_mail(title,message)

def transfer_date_stocks(date):

    filter_stocks_multi_process_v2(date, 126, '60min', 'buy3')
    for i in range(1, 9):
        un_filter_stock_count = check_filter_stocks_multi_process_v2(date, 126, '60min', 'buy3')
        if un_filter_stock_count == 0:
            break

    filter_stocks_multi_process_v2(date, 60, '30min', 'buy3')
    for i in range(1, 9):
        un_filter_stock_count = check_filter_stocks_multi_process_v2(date, 60, '30min', 'buy3')
        if un_filter_stock_count == 0:
            break

    filter_stocks_multi_process_v2(date, 30, '15min', 'buy3')
    for i in range(1, 9):
        un_filter_stock_count = check_filter_stocks_multi_process_v2(date, 30, '15min', 'buy3')
        if un_filter_stock_count == 0:
            break

    # filter_stocks_multi_process_v2(date, 126, '60min', 'buy2')
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process_v2(date, 126, '60min', 'buy2')
    #     if un_filter_stock_count == 0:
    #         break
    #
    # filter_stocks_multi_process_v2(date, 126, '60min', 'buy1')
    # for i in range(1, 9):
    #     un_filter_stock_count = check_filter_stocks_multi_process_v2(date, 126, '60min', 'buy1')
    #     if un_filter_stock_count == 0:
    #         break




def filter_daily_stocks(filter_date):
    tsds = TSDataSource()
    transfer_date_stocks(tsds.formatDateTS(filter_date))

def filter_daily_stocks_alpha_1(filter_date):
    tsds = TSDataSource()
    trasnfer_date = ''
    t_date_arr_cursor = get_transfer_date()
    t_date_arr = []
    for dac in t_date_arr_cursor:
        if dac.transferDate not in t_date_arr:
            t_date_arr.append(dac.transferDate)
    if len(t_date_arr) == 0:
        transfer_date_stocks(tsds.formatDateTS(filter_date))
    else:
        trasnfer_date = t_date_arr[0]
        diff_days_count = (tsds.toDate1(filter_date) - tsds.toDate1(trasnfer_date)).days
        print('transfer_date:',trasnfer_date,'diff_days_count:',diff_days_count,'filterDate:',filter_date)
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),tsds.formatDateTS(trasnfer_date), diff_days_count, 'D', 'buy3')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, 'D',
        #                                                    'buy2')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, 'D',
        #                                                    'buy1')
        filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
                                                           tsds.formatDateTS(trasnfer_date), diff_days_count, '60min',
                                                           'buy3')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '60min',
        #                                                    'buy2')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '60min',
        #                                                    'buy1')

        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '30min',
        #                                                    'buy3')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '30min',
        #                                                    'buy2')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '30min',
        #                                                    'buy1')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '30min',
        #                                                    'seg_buy')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, '60min',
        #                                                    'seg_buy')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),
        #                                                    tsds.formatDateTS(trasnfer_date), diff_days_count, 'D',
        #                                                    'seg_buy')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),tsds.formatDateTS(trasnfer_date), diff_days_count, '60min', 'buy3')
        # filter_stocks_multi_process_with_transfer_stock_v1(tsds.formatDateTS(filter_date),tsds.formatDateTS(trasnfer_date), diff_days_count, '30min', 'buy3')
        create_transfer_date(filter_date)




if __name__ == '__main__': 
    pd.set_option('display.max_rows', 12500)
    pd.set_option('display.max_columns', 12500)
    # filter_stocks_rise('20、23-07-03','30min','buy3')
    tsds = TSDataSource()
    dateArr = reversed(tsds.getTradeDate('20240101','20240603').tolist())
    # dateArr = ['20231228']
    print(dateArr)
    for date in dateArr:
        filter_daily_stocks(tsds.formatDateDB(date))