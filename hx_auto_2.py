"""
Demonstrates how to use the blocking scheduler to schedule a job that executes on 3 second
intervals.
"""
# https://medium.com/codex/setup-a-python-script-as-a-service-through-systemctl-systemd-f0cc55a42267
# https://www.cnblogs.com/leffss/p/11912364.html
# https://unix.stackexchange.com/questions/225401/how-to-see-full-log-from-systemctl-status-service

# 定时任务 https://www.cnblogs.com/gcgc/p/11594467.html1

import calendar
import random
from multiprocessing import Pool

from ESHangYe import ESHangYe
from db.basic.DailyStockHangYeModel import create_day_record as hy_create_day_record
from db.basic.DailyStockHangYeModel import delete_hangye_code_date as hy_delete_hangye_code_date
from db.basic.DayRecordModel import get_sorted_day_record
from db.basic.DayRecordModel import get_sorted_day_record_31
# from ts_hx_finder import *
from ts_hx_finder_c5_cdb import buy_sell
from ts_main import TSMain
from ts_data_source import  TSDataSource

from db.basic.QSStockRecordModel import  create_qs_stock_record
from db.basic.QSStockRecordModel import get_qs_stock_list

from db.basic.HXStockRecordModel import  create_hx_stock_record
from db.basic.HXStockRecordModel import get_hx_stock_list

from db.basic.CondidateStockModel import *
from db.basic.FilterKindStockModel import *

import talib as ta
import math

from ts_hx_chart import buy_sell as chart_buy_sell
import numpy as np
import time

from ts_hx_finder_c1_cdb2 import make_fenxing
from ts_hx_finder_c1_cdb2 import buy_sell as c1_buy_sell
from ts_hx_finder_c1_cdb2 import restore_lines
from ts_hx_finder_c1_cdb2 import buy_point1
from ts_hx_finder_c1_cdb2 import buy_point2_2
from ts_hx_finder_c1_cdb2 import buy_point23
from ts_hx_finder_c1_cdb2 import buy_point3_des
from ts_hx_finder_c1_cdb2 import get_pivot
from ts_hx_finder_c1_cdb2 import process_pivot

from YQQJT2025_1 import analysis_lines25
from db.basic.DayRecordModel import *
from db.basic.TwoLevelUniverseModel26 import get_universe_day_stock_list2

from YQQJT2026_7 import filter_up_zs_zg_stocks_by_date2
from  db.basic.TwoLevelUniverseModel26  import get_universe_day_stock_list2222
from db.basic.TwoLevelUniverseModel26 import create_stock_universe_item
from db.basic.TwoLevelUniverseModel26 import remove_universe_stock

def tickRun(date):
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, 30)
    p = Pool(30)
    print('split_list:', split_list)
    process_list = []
    tsmain = TSMain()
    for s in split_list:
        p.apply_async(t1, args=(s,date,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def t1(x,date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:',date,'formtDateDB:',date_for_db)
    for i in x:
        try:
            if str(i).startswith('300') or str(i).startswith('301'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688') or str(i).startswith('689'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            # name = str(tsds.getStockName(i))
            # if 'ST' in name:
            #    print('------------------------ST not process:', i)
            #    continue

            print('processing:', i, 'freq:', '******************************************************************1min')
            df1min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                          '1min')
            buy_sell(i, date_for_db, df1min, '1min')


            print('processing:', i, 'freq:', '******************************************************************5min')
            df5min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                            '5min')
            # print(df15min)
            buy_sell(i, date_for_db, df5min, '5min')

            print('processing:', i, 'freq:', '******************************************************************15min')
            df15min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250), date,
                                            '15min')
            # print(df15min)
            buy_sell(i, date_for_db, df15min, '15min')

            print('processing:', i, 'freq:', '*******************************************************************30min')
            df30min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250 * 2), date,
                                            '30min')
            buy_sell(i, date_for_db, df30min, '30min')

            print('processing:', i, 'freq:', '*******************************************************************60min')
            df60min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250 * 2 * 2), date,

                                            '60min')
            # for a60 in range(0,4):
            #     print('looping:', a60)
            #     buy_sell(str(i), date_for_db, df60min, '60min')
            #     df60min = df60min.iloc[:-1, :]
            #     print(df60min['trade_time'].values[-1])
            buy_sell(i, date_for_db, df60min, '60min')

            # print('processing:', i, 'freq:', '***********************************************************************120min')
            # df120min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2), self.tsds.getPreDate(),
            #                                      '120min')
            # buy_sell(i, self.tsds.getCurrentDate(), df120min)

            print('processing:', i, 'freq:',
                 '******************************************************************************D')
            df1d = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date,250 * 2 * 2 * 2 * 2), date,
                                        'D')
            buy_sell(i, date_for_db, df1d, 'D')

            # print('processing:', i, 'freq:',
            #       '******************************************************************************WEEK')
            # dfWeek = tsds.getWeekStockInfo(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2 * 2), date)
            # buy_sell(i, date_for_db, dfWeek, 'WEEK')

        except Exception as e:
            print('error:',e)

def tickRun_quick(date):
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, 30)
    p = Pool(30)
    print('split_list:', split_list)
    process_list = []
    tsmain = TSMain()
    for s in split_list:
        p.apply_async(t1_quick, args=(s,date,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def tickRun_quick2(date):
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, 16)
    p = Pool(16)
    print('split_list:', split_list)
    process_list = []
    tsmain = TSMain()
    for s in split_list:
        p.apply_async(t1_quick2, args=(s,date,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def tickRun_quick3(filteredStockDate,date):
    stock_l1_cursor = filter_up_zs_zg_stocks_by_date2(date=filteredStockDate,type='day_buy3')
    for cs in stock_l1_cursor:
        create_day_record(code=str(cs), date=str(date), type=str('buy'), subType='day_buy3',
                          freq=str('30min'), weiInfo=str(''))

def tickRun_quick31(filteredStockDate,date):
    stock_l1_cursor = get_universe_day_stock_list2222(date=filteredStockDate,type='day_buy3')
    for cs in stock_l1_cursor:
        create_stock_universe_item(code=str(cs.code), date=str(date), type=str(cs.type), freq=str(cs.freq),
                                   downLineSize=str(cs.downLineSize), downZSSize=str(cs.downZSSize),
                                   lastDownZS=str(cs.lastDownZS), lastDownZSZG=str(cs.lastDownZSZG),
                                   upLineSize=str(cs.upLineSize), upZSSize=str(cs.upZSSize), firstUpZS=str(cs.firstUpZS),
                                   firstUpZSZD=str(cs.firstUpZSZD), closePrice=str(cs.closePrice), closeDate=str(cs.closeDate),
                                   trend=str(cs.trend), upRise=str(cs.upRise), oneMinuteSignal=str(cs.oneMinuteSignal),
                                   fiveMinuteSignal=str(cs.fiveMinuteSignal), startPrice=str(cs.startPrice),
                                   lastZS=str(cs.lastZS), isEnterZSLineGG=str(cs.isEnterZSLineGG),
                                   lastL2LineTrend=str(cs.lastL2LineTrend), checkBuySignal=str(cs.checkBuySignal),
                                   lastZSSize=str(cs.lastZSSize))

def t1_quick2(x, date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:', date, 'formtDateDB:', date_for_db)
    for i in x:
        try:
            if str(i).startswith('300'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('301'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue

            print('processing:', i, 'freq:',
                  '******************************************************************1min')
            dft = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250*2*2*2), date,
                                            '1min',page=6)
            code = i
            freq = '1min'
            # df1, lines, pro_a, trails = c1_buy_sell(code=code, date=date, dft=dft, freq=freq, level=0, lines=[])
            # df1_l1, lines_l1, pro_a_l1, trails_l1 = c1_buy_sell(code=code, date=date, dft=df1, freq=freq, level=1,
            #                                                  lines=lines)
            # df1_l2, lines_l2, pro_a_l2, trails_l2 = c1_buy_sell(code=code, date=date, dft=df1, freq=freq, level=2,
            #                                                  lines=lines_l1)
            print('Start make fenxing')
            fx_df = make_fenxing(code=code, date=date, dft=dft, freq=freq)
            print('end make fenxing')
            fx_df_0 = fx_df.copy()
            fx_df_1 = fx_df.copy()
            fx_df_2 = fx_df.copy()
            df1, lines, pro_a, trails,buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_0, freq=freq, level=0, lines=[])
            df1_l1, lines_l1, pro_a_l1, trails_l1,buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_1, freq=freq, level=1,
                                                             lines=lines)

            df1_l2, lines_l2, pro_a_l2, trails_l2,buy_list = c1_buy_sell(code=code, date=date, dft=fx_df_2, freq=freq, level=2,
                                                             lines=lines_l1)
            check_buy_signal = ''
            l30min_level_last_line = lines_l2[-1]
            if l30min_level_last_line['start_price'] < l30min_level_last_line['end_price']:
                l30min_level_last_line = lines_l2[-2]
                cutted_lines_l2 = restore_lines(lines_l2[:-1])
                a, tails = get_pivot(cutted_lines_l2)
                pro_a = process_pivot(a)
                signal, interval = buy_point1(pro_a, tails)
                if signal:
                    check_buy_signal = 'buy1'
                signal, interval = buy_point2_2(pro_a, tails)
                if signal:
                    check_buy_signal = 'buy2'
                signal, interval = buy_point3_des(pro_a, tails)
                if signal:
                    check_buy_signal = 'buy3'
                signal, interval = buy_point23(pro_a, tails)
                if signal:
                    check_buy_signal = 'buy3'
                print('check_buy_signal_3:', check_buy_signal)
            if check_buy_signal != '':
                create_day_record(code=str(code),date=str(date),type=str('buy'),subType=str(check_buy_signal),freq=str('30min'),weiInfo=str(''))
        except Exception as e:
            print('error:', e)

def tickRun_quick_tl(date):
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, 30)
    p = Pool(30)
    print('split_list:', split_list)
    process_list = []
    tsmain = TSMain()
    for s in split_list:
        p.apply_async(t1_quick_tl, args=(s,date,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')

def t1_quick(x, date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:', date, 'formtDateDB:', date_for_db)
    for i in x:
        try:
            if str(i).startswith('300'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            # name = str(tsds.getStockName(i))
            # if 'ST' in name:
            #    print('------------------------ST not process:', i)
            #    continue

            # print('processing:', i, 'freq:',
            #       '******************************************************************1min')
            # df1min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
            #                                '1min')
            # buy_sell(i, date_for_db, df1min, '1min')
            #
            # print('processing:', i, 'freq:',
            #       '******************************************************************5min')
            # df5min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
            #                                '5min')
            # # print(df15min)
            # buy_sell(i, date_for_db, df5min, '5min')
            #
            print('processing:', i, 'freq:',
                  '******************************************************************15min')
            df15min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                            '15min')
            # print(df15min)
            buy_sell(i, date_for_db, df15min, '15min')

            print('processing:', i, 'freq:',
                  '*******************************************************************30min')
            df30min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2), date,
                                            '30min')
            buy_sell(i, date_for_db, df30min, '30min')

            print('processing:', i, 'freq:',
                  '*******************************************************************60min')
            df60min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2 * 2), date,

                                            '60min')
            buy_sell(i, date_for_db, df60min, '60min')



            # print('processing:', i, 'freq:', '*****************************************120min')
            # df120min = tsds.getStockInfoFreq(i, tsds.getStartDate(250*2*2*2), tsds.getPreDate(),
            #                                      '120min')
            # buy_sell(i, tsds.getCurrentDate(), df120min,'120min')

            # print('processing:', i, 'freq:',
            #       '******************************************************************************D')
            # df1d = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2), date,
            #                              'D')
            # buy_sell(i, date_for_db, df1d, 'D')

            # print('processing:', i, 'freq:',
            #       '******************************************************************************WEEK')
            # dfWeek = tsds.getWeekStockInfo(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2 * 2), date)
            # buy_sell(i, date_for_db, dfWeek, 'WEEK')

        except Exception as e:
            print('error:', e)

def t1_quick_tl(x, date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:', date, 'formtDateDB:', date_for_db)
    for i in x:
        try:
            if str(i).startswith('300'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            # name = str(tsds.getStockName(i))
            # if 'ST' in name:
            #    print('------------------------ST not process:', i)
            #    continue

            print('processing:', i, 'freq:',
                  '******************************************************************1min')
            df1min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                           '1min')
            buy_sell(i, date_for_db, df1min, '1min')

            print('processing:', i, 'freq:',
                  '******************************************************************5min')
            df5min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                           '5min')
            # print(df15min)
            buy_sell(i, date_for_db, df5min, '5min')

            print('processing:', i, 'freq:',
                  '******************************************************************15min')
            df15min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250), date,
                                            '15min')
            # print(df15min)
            buy_sell(i, date_for_db, df15min, '15min')

            print('processing:', i, 'freq:',
                  '*******************************************************************30min')
            df30min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2), date,
                                            '30min')
            buy_sell(i, date_for_db, df30min, '30min')

            print('processing:', i, 'freq:',
                  '*******************************************************************60min')
            df60min = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2 * 2), date,

                                            '60min')
            buy_sell(i, date_for_db, df60min, '60min')



            # print('processing:', i, 'freq:', '*****************************************120min')
            # df120min = tsds.getStockInfoFreq(i, tsds.getStartDate(250*2*2*2), tsds.getPreDate(),
            #                                      '120min')
            # buy_sell(i, tsds.getCurrentDate(), df120min,'120min')

            print('processing:', i, 'freq:',
                  '******************************************************************************D')
            df1d = tsds.getStockInfoFreq(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2), date,
                                         'D')
            buy_sell(i, date_for_db, df1d, 'D')

            # print('processing:', i, 'freq:',
            #       '******************************************************************************WEEK')
            # dfWeek = tsds.getWeekStockInfo(i, tsds.getStartByEdate2(date, 250 * 2 * 2 * 2 * 2 * 2), date)
            # buy_sell(i, date_for_db, dfWeek, 'WEEK')

        except Exception as e:
            print('error:', e)
def t1_sell_loop(x,date):
    tsds = TSDataSource()
    date_for_db = tsds.formatDateDB(date)
    print('date:',date,'formtDateDB:',date_for_db)
    for i in x:
        try:
            if str(i).startswith('300'):
                print('------------------------cyb NOT HANDLE:', i)
                continue
            if str(i).startswith('688'):
                print('------------------------kcb NOT HANDLE:', i)
                continue
            if str(i).endswith('BJ'):
                print('------------------------bjs NOT HANDLE:', i)
                continue
            # name = str(tsds.getStockName(i))
            # if 'ST' in name:
            #    print('------------------------ST not process:', i)
            #    continue

            print('processing:', i, 'freq:', '******************************************************************1min')
            df1min = tsds.getStockInfoFreq(str(i), tsds.getStartByEdate2(date, 250), str(date),
                                           '1min')
            for a1 in range(0, 12 * 4 * 5):
                print('looping:', a1)
                buy_sell(str(i), date_for_db, df1min, str('1min_' + str(a1)))
                # df5min = df5min[::-1].reset_index(drop=True)
                df1min = df1min.iloc[:-1, :]
                print(df1min['trade_time'].values[-1])

            print('processing:', i, 'freq:', '******************************************************************5min')
            df5min = tsds.getStockInfoFreq(str(i), tsds.getStartByEdate2(date,250), str(date),
                                            '5min')
            for a5 in range(0,12*4):
                print('looping:',a5)
                buy_sell(str(i), date_for_db, df5min, str('5min_' + str(a5)))
                #df5min = df5min[::-1].reset_index(drop=True)
                df5min = df5min.iloc[:-1, :]
                print(df5min['trade_time'].values[-1])


            print('processing:', i, 'freq:', '******************************************************************15min')
            df15min = tsds.getStockInfoFreq(str(i), tsds.getStartByEdate2(date,250), str(date),
                                            '15min')
            for a15 in range(0,4*4):
                print('looping:',a15)
                buy_sell(str(i), date_for_db, df15min, str('15min_' + str(a15)))
                df15min = df15min.iloc[:-1, :]
                print(df15min['trade_time'].values[-1])


            print('processing:', i, 'freq:', '*******************************************************************30min')
            df30min = tsds.getStockInfoFreq(str(i), tsds.getStartByEdate2(date,250 * 2), str(date),
                                            '30min')
            for a30 in range(0,2*4):
                print('looping:', a30)
                buy_sell(str(i), date_for_db, df30min, str('30min_' + str(a30)))
                df30min = df30min.iloc[:-1, :]
                print(df30min['trade_time'].values[-1])

        except Exception as e:
            print('error:',e)

def getWorkDaysByRange(year,month):
    daysArr = []
    cal = calendar.Calendar()
    for week in cal.monthdayscalendar(year, month):
        for i, day in enumerate(week):
            # not this month's day or a weekend
            if day == 0 or i >= 5:
                continue
            dayStr = str(year)+'-'
            if month < 10:
                dayStr = dayStr + '0'+str(month)+'-'
            else:
                dayStr = dayStr + str(month)+'-'
            if day < 10:
                dayStr = dayStr + '0' + str(day)
            else:
                dayStr = dayStr  + str(day)
            #print(dayStr)
            daysArr.append(dayStr)
    return daysArr


def getWorkDaysByRange2(year,month):
    daysArr = []
    cal = calendar.Calendar()
    for week in cal.monthdayscalendar(year, month):
        for i, day in enumerate(week):
            # not this month's day or a weekend
            if day == 0 or i >= 5:
                continue
            dayStr = str(year)+''
            if month < 10:
                dayStr = dayStr + '0'+str(month)+''
            else:
                dayStr = dayStr + str(month)+''
            if day < 10:
                dayStr = dayStr + '0' + str(day)
            else:
                dayStr = dayStr  + str(day)
            #print(dayStr)
            daysArr.append(dayStr)
    return daysArr

def getCurrentDate():
    cDate = time.strftime('%Y-%m-%d')
    # print(cDate)
    return cDate


def getCurrentDate2():
    cDate = time.strftime('%Y%m%d')
    # print(cDate)
    return cDate


def downloadHangYeInfo(date):
    code_list  = get_sorted_day_record(date)
    eshangye = ESHangYe()
    hy_delete_hangye_code_date(date)
    recode_arr = []
    for cl in code_list:
        if cl.code.lower() not in recode_arr:
            recode_arr.append(cl.code.lower())
    for code in recode_arr:
        try:
            kcode, kname = eshangye.getHangYeBasic(code)
            hy_create_day_record(code, date, kcode, kname)
            time.sleep(2)
        except Exception as e:
            print(e)

def generate_date_txt(date):
    result = get_sorted_day_record(date)
    file_path = 'D:\selected_stocks\\'+date+'.txt'
    f = open(file_path, 'w')
    for r in result:
        code = r.code
        f.write(code)
        f.write('\n')
    f.close()

def generate_date_txt_buy3(date):
    result = get_sorted_day_record_31(date)
    file_path = 'D:\selected_stocks\\'+date+'_buy3.txt'
    f = open(file_path, 'w')
    for r in result:
        code = r.code
        f.write(code)
        f.write('\n')
    f.close()


def generate_date_sell_txt(date):
    result = []#get_sorted_day_record_sell(date)
    file_path = 'D:\selected_stocks\\'+date+'_sell.txt'
    f = open(file_path, 'w')
    for r in result:
        code = r.code
        f.write(code)
        f.write('\n')
    f.close()

def cal_buy_code_times(date):
    tsds = TSDataSource()
    calDayList =tsds.getPreDateList(date,10)

#下载强势股票
def download_qs_stock_list(date):
    eshy = ESHangYe()
    respDict = eshy.get_qs_stock_date(date)
    qs_stock_list = respDict['data']['pool']
    for stock in qs_stock_list:
        c1 = stock['c']
        c2  = 'SZ'
        if stock['m'] == 0:
            c2 = 'SZ'
        elif stock['m'] == 1:
            c2 = 'SH'
        else:
            c2 = 'BJ'
        create_qs_stock_record(c1+'.'+c2,stock['n'],date,stock['hybk'],str(stock))

#下载候选股票
def download_hx_stock_list(date):
    tsds = TSDataSource()
    date_db = tsds.formatDateDB(date)
    sorted_list = get_sorted_day_record_31(date_db)
    stype = 'buy3'
    for stock in sorted_list:
        scode = stock.code
        dateReturn = tsds.getStockDateReturn(scode,date)
        if dateReturn>=3:
            dateReturnDB = str(round(dateReturn,2))
            create_hx_stock_record(scode,date_db,dateReturnDB,stype)

def download_60min_stock(date,cadidateDate):
    tsds = TSDataSource()
    dateTS = tsds.formatDateTS(date)
    stock_list = []#get_day_record_freq_subtype(str(date),'buy','buy3','60min')
    for sl in stock_list:
        df = tsds.getStockInfoFreq(sl.code,tsds.getStartByEdate2(dateTS,250),dateTS,'D')
        closePrice = df['close'].values[-1]
        volumn = df['vol'].values[-1]
        macd, macdsignal, macdhist = ta.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        macd_1 = round(macdhist.values[-1]*2,2)

        new_df = tsds.getStockInfoFreq(sl.code, tsds.getStartByEdate2(cadidateDate, 250), cadidateDate, 'D')
        newClosePrice = new_df['close'].values[-1]
        newVolumn = new_df['vol'].values[-1]
        newmacd, newmacdsignal, newmacdhist = ta.MACD(new_df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        new_macd_1 = round(newmacdhist.values[-1] * 2, 2)

        sub30ZSStartTime,sub30ZSEndTime,sub30ZSInfo = findzs(sl.code,cadidateDate,'30min')
        sub15ZSStartTime, sub15ZSEndTime, sub15ZSInfo = findzs(sl.code, cadidateDate, '15min')
        sub05ZSStartTime, sub05ZSEndTime, sub05ZSInfo = findzs(sl.code, cadidateDate, '5min')

        create_candidate_stock(tsds.formatDateDB(cadidateDate),sl.code,str(date),'buy','buy3','60min',str(closePrice),str(macd_1),str(volumn),str(newClosePrice),str(new_macd_1),str(newVolumn),
                               sub30ZSStartTime,sub30ZSEndTime,sub30ZSInfo,
                               sub15ZSStartTime,sub15ZSEndTime,sub15ZSInfo,
                               sub05ZSStartTime, sub05ZSEndTime, sub05ZSInfo
                               )



def download_filter_kind_stock_date_diff_multi_process(candidateDate):
    tsds = TSDataSource()
    daysArr = tsds.getPreDateList(tsds.formatDateDB(candidateDate),90)
    random.shuffle(daysArr)
    split_list = np.array_split(daysArr, 20)
    p = Pool(20)
    print('split_list:', split_list)
    for s in split_list:
        p.apply_async(download_filter_kind_stock_date_diff_t1, args=(s, candidateDate,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')

def download_filter_kind_stock_date_diff_t1(subDaysArr,candidateDate):
    for date in subDaysArr:
        print('processing date:', date)
        try:
            download_filter_kind_stock(date, candidateDate,'60min','buy3')
        except Exception as e:
            print(e)
def download_filter_kind_stock(date,filterKindDate,freq,type):
    print('1')
    tsds = TSDataSource()
    dateTS = tsds.formatDateTS(date)
    stock_list = []#get_day_record_freq_subtype(str(date), 'buy', type, freq)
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
def download_candidate_stock_month(year,month):
    daysArr = getWorkDaysByRange(year,month)
    tsds = TSDataSource()
    for date in daysArr:
        print('processing date:',date)
        download_60min_stock(date,tsds.getCurrentDate2())


def download_candidate_stock_date_diff_multi_process(candidateDate):
    tsds = TSDataSource()
    daysArr = tsds.getPreDateList(tsds.formatDateDB(candidateDate),60)
    random.shuffle(daysArr)
    split_list = np.array_split(daysArr, 20)
    p = Pool(20)
    print('split_list:', split_list)
    for s in split_list:
        p.apply_async(download_candidate_stock_date_diff_t1, args=(s, candidateDate,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')

def download_candidate_stock_date_diff_t1(subDaysArr,candidateDate):
    for date in subDaysArr:
        print('processing date:', date)
        try:
            download_60min_stock(date, candidateDate)
        except Exception as e:
            print(e)

def download_candidate_stock_date_diff(candidateDate):
    #clean_candidate_stock()
    tsds = TSDataSource()
    daysArr = tsds.getPreDateList(tsds.formatDateDB(candidateDate),30)
    for date in daysArr:
        print('processing date:',date)
        download_60min_stock(date,candidateDate)


def findzs(code,date,freq):
    tsds = TSDataSource()
    df = tsds.getStockInfoFreq(code=code,startDate=tsds.getStartByEdate2(date,250*2),endDate=date,freq=freq)
    df1, lines,tails, pro_a, buy_list = chart_buy_sell(code, date, df, freq)
    #for zs in pro_a:
    zs = pro_a[-1]
    start_index = zs.start_index
    end_index = zs.end_index
    startDate = df1['trade_time'].values[start_index]
    endDate = df1['trade_time'].values[end_index]
    zsDict = {}
    zsDict['zg'] = zs.zg
    zsDict['gg'] = zs.gg
    zsDict['zd'] = zs.zd
    zsDict['dd'] = zs.dd
    zsInfo = str(zsDict)
    print('startDate:',startDate,'endDate:',endDate)
    return startDate,endDate,zsInfo

if __name__ == '__main__':
    #daysArr = getWorkDaysByRange2(2018,2)
    #index = daysArr.index('20220201')
    #for i in range(0,len(daysArr)):
    #    date = daysArr[i]
    #    print('processing date:',date)
    #    tickRun(date)
    #    #download_candidate_stock_date_diff(date)
        #download_hx_stock_list(date)
    #download_qs_stock_list('20220110')
    #download_hx_stock_list('20220119')
    #generate_date_txt_buy3('2022-02-14')
    #download_candidate_stock_month(2022,2)
    #download_candidate_stock_month(2022, 3)
    #findzs('600129.SH','20220302','30min')
    # clean_candidate_stock()
    # tsds = TSDataSource()
    # daysArr = tsds.getPreDateList(tsds.formatDateDB(tsds.getCurrentDate2()), 30)
    # for date in daysArr:
    #     candidateDate = tsds.formatDateTS(date)
    #     print('candidateDate:',candidateDate)
    #     download_candidate_stock_date_diff(candidateDate)
    #download_candidate_stock_date_diff('20220324')
    #download_candidate_stock_date_diff_multi_process('20220509')

    # tickRun('20220514')
    # download_filter_kind_stock('2022-10-10','20221111','60min','buy3')
    download_filter_kind_stock_date_diff_multi_process('20221111')