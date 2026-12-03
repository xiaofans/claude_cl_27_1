"""
Demonstrates how to use the blocking scheduler to schedule a job that executes on 3 second
intervals.
"""
# https://medium.com/codex/setup-a-python-script-as-a-service-through-systemctl-systemd-f0cc55a42267
# https://www.cnblogs.com/leffss/p/11912364.html
# https://unix.stackexchange.com/questions/225401/how-to-see-full-log-from-systemctl-status-service

# 定时任务 https://www.cnblogs.com/gcgc/p/11594467.html

import os
import random
from multiprocessing import Pool

import requests
from apscheduler.schedulers.blocking import BlockingScheduler

from ESHangYe import ESHangYe
from ESTrader2 import ESTrader2
from ESTraderDABAN import ESTraderDABAN
from ESTraderDIXI import ESTraderDIXI
from ESTraderHYMax import ESTraderHYMax
from YQTrader import ESTraderMasterSina11
from db.basic.DailyStockHangYeModel import create_day_record as hy_create_day_record
from db.basic.DailyStockHangYeModel import delete_hangye_code_date as hy_delete_hangye_code_date
from db.basic.TSBuySellRecordModel import create_day_record as ts_create_day_record
from db.basic.TSBuySellRecordModel import get_day_record as ts_get_day_record
from ts_hx_finder import *
from ts_main import TSMain
from ts_trading_s import TSTradingS

from hx_auto_daily_run import tickAutoRun
from ocr.east_money import getClient
import json
from push.push_mail import send_qq_mail
from hx_filter_kind_stock import recommend_dialy_stock
from db.basic.TwoLevelUniverseModel import get_universe_day_stock_list3
from TwoLevelFilterStockIdea4bu import filter_daily_stocks_and_push
from YQ2Real import filter_freq_buy_stocks


def trading():
    print('!!!------gogogo-------make money--!!!')
    esTrader = ESTrader2(True)
    realBuyArr = esTrader.trade_day()
    requestPush('realBuy', realBuyArr)


def before_trading():
    print('===before_trading===')
    tsds = TSDataSource()
    curDate = tsds.getCurrentDate()
    filter_daily_stocks_and_push(curDate)
    # cursor_tl = get_universe_day_stock_list3(date=curDate,wstate='new_zs_up')
    # total_arr = []
    # for c in cursor_tl:
    #     if c.code not in total_arr:
    #         total_arr.append(c.code)
    # requestPush(curDate + " 今日推荐", cursor_tl)
    # recommend1 = recommend_dialy_stock(curDate,'60min','buy3')
    # requestPush(curDate+" 今日推荐-60MIN", recommend1)
    # recommend2 = recommend_dialy_stock(curDate, '30min', 'buy3')
    # requestPush(curDate+" 今日推荐-30MIN", recommend2)

    tsds = TSDataSource()
    esTrader = ESTraderMasterSina11(True)
    curDate = tsds.getCurrentDate()
    print('curDate:', curDate)
    try:
        sellArr = esTrader.process_daily_sell_stock(curDate)
        requestPush('preSellArr', sellArr)
    except Exception as e:
        try:
            esTrader = ESTraderMasterSina11(True)
            sellArr = esTrader.process_daily_sell_stock(curDate)
            requestPush('preSellArr', sellArr)
        except Exception as e2:
            esTrader = ESTraderMasterSina11(True)
            sellArr = esTrader.process_daily_sell_stock(curDate)
            requestPush('preSellArr', sellArr)
    print('==================END========================')


def tradingMaster():
    print('===tradingMaster===')
    print('!!!------gogogo-------make money--!!!')
    tsds = TSDataSource()
    esTrader = ESTraderMasterSina11(True)
    curDate = tsds.getCurrentDate()
    print('curDate:',curDate)
    try:
        realBuyArr = esTrader.trade_day(curDate)
        requestPush('realBuy', realBuyArr)
    except Exception as e :
        try:
            esTrader = ESTraderMasterSina11(True)
            realBuyArr = esTrader.trade_day(curDate)
            requestPush('realBuy', realBuyArr)
        except Exception as e2:
            esTrader = ESTraderMasterSina11(True)
            realBuyArr = esTrader.trade_day(curDate)
            requestPush('realBuy', realBuyArr)
    print('==================END========================')



def after_trading():
    print('===after_trading===')
    esTrader = ESTraderMasterSina11(False)
    try:
        accountInfoDict = esTrader.updateAccountMoney()
        requestPush("盘后",accountInfoDict)
    except Exception as e:
        try:
            esTrader = ESTraderMasterSina11(False)
            accountInfoDict = esTrader.updateAccountMoney()
            requestPush("盘后", accountInfoDict)
        except Exception as e:
            esTrader = ESTraderMasterSina11(False)
            accountInfoDict = esTrader.updateAccountMoney()
            requestPush("盘后", accountInfoDict)
    print('==================END========================')


def tick():
    print('tick,,,')
    tsmain = TSMain()
    tsmain.mainRunFreq()
    # tsmain.tickRun()
    # tsmain.mainRunFreq('60min')
    # mainRun()
    print('tick finish,,')
    # print('Tick! The time is: %s' % datetime.now())

def tick5M15M():
    print('===============tick start==================')
    tickAutoRun()
    print('===============tick edn==================')


def tickRun():
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    random.shuffle(stocks)
    split_list = np.array_split(stocks, 20)
    p = Pool(20)
    print('split_list:', split_list)
    process_list = []
    tsmain = TSMain()
    for s in split_list:
        p.apply_async(t1, args=(s,))
        # p = Process(target=self.mainRunFreq2, args=(s,))
        # p.start()
        # p.join()
    print('Waiting for all subprocesses done...')
    p.close()
    p.join()
    print('All subprocesses done.')


def t1(x):
    tsds = TSDataSource()
    for i in x:
        try:
            print('processing:', i, 'freq:', '******************************************************************15min')
            df15min = tsds.getStockInfoFreq(i, tsds.getStartDate(250), tsds.getCurrentDate(),
                                            '15min')
            # print(df15min)
            buy_sell(i, tsds.getCurrentDate(), df15min, '15min')

            print('processing:', i, 'freq:', '*******************************************************************30min')
            df30min = tsds.getStockInfoFreq(i, tsds.getStartDate(250 * 2), tsds.getCurrentDate(),
                                            '30min')
            buy_sell(i, tsds.getCurrentDate(), df30min, '30min')

            print('processing:', i, 'freq:', '*******************************************************************60min')
            df60min = tsds.getStockInfoFreq(i, tsds.getStartDate(250 * 2 * 2), tsds.getCurrentDate(),

                                            '60min')
            buy_sell(i, tsds.getCurrentDate(), df60min, '60min')

            # print('processing:', i, 'freq:', '***********************************************************************120min')
            # df120min = self.tsds.getStockInfoFreq(i, self.tsds.getStartDate(250*2*2*2), self.tsds.getPreDate(),
            #                                      '120min')
            # buy_sell(i, self.tsds.getCurrentDate(), df120min)

            print('processing:', i, 'freq:',
                  '******************************************************************************D')
            df1d = tsds.getStockInfoFreq(i, tsds.getStartDate(250 * 2 * 2 * 2 * 2), tsds.getCurrentDate(),
                                         'D')
            buy_sell(i, tsds.getCurrentDate(), df1d, 'D')
        except Exception as e:
            print('error:',e)


def getCurrentDate():
    cDate = time.strftime('%Y-%m-%d')
    # print(cDate)
    return cDate


def downloadHangYeInfo(code_list):
    tsds = TSDataSource()
    eshangye = ESHangYe()
    hy_delete_hangye_code_date(tsds.getCurrentDate())
    recode_arr = []
    for cl in code_list:
        if cl.code.lower() not in recode_arr:
            recode_arr.append(cl.code.lower())
    for code in recode_arr:
        kcode, kname = eshangye.getHangYeBasic(code)
        hy_create_day_record(code, tsds.getCurrentDate(), kcode, kname)
        time.sleep(1)


def pushStocks3():
    # tsmain = TSMain()
    # dict = tsmain.inBuyingStocks()
    # requestPush('buying', dict)
    tsds = TSDataSource()
    trades = TSTradingS()
    records = get_day_record(tsds.getCurrentDate())
    buy1Arr = []
    buy2Arr = []
    buy23Arr = []
    buy3Arr = []
    for r in records:
        time.sleep(1)
        canBuy, supportPrice = trades.stockCanBuy(r.code, tsds.getCurrentDate())
        supportPriceStr = str(supportPrice)
        if r.subType == 'buy1' and canBuy:
            buy1Arr.append(r.code)
            ts_create_day_record(r.code, tsds.getCurrentDate(), 'buy', r.subType, supportPriceStr)
        elif r.subType == 'buy2' and canBuy:
            buy2Arr.append(r.code)
            ts_create_day_record(r.code, tsds.getCurrentDate(), 'buy', r.subType, supportPriceStr)
        elif r.subType == 'buy23' and canBuy:
            buy23Arr.append(r.code)
            ts_create_day_record(r.code, tsds.getCurrentDate(), 'buy', r.subType, supportPriceStr)
        elif r.subType == 'buy3' and canBuy:
            buy3Arr.append(r.code)
            ts_create_day_record(r.code, tsds.getCurrentDate(), 'buy', r.subType, supportPriceStr)
    # 解析行业信息
    try:
        downloadHangYeInfo(ts_get_day_record(tsds.getCurrentDate()))
    except Exception as e:
        print('dowload hangye info error...')
    dict = {'buy1': buy1Arr, 'buy2': buy2Arr, 'buy3': buy3Arr, 'buy23': buy23Arr}
    print('dict:', dict)
    requestPush('buying', dict)
    return dict


def pushStocks2(date):
    records = get_day_record(date)
    buy1Arr = []
    buy2Arr = []
    buy23Arr = []
    buy3Arr = []
    segBuyArr = []
    sell1Arr = []
    sell2Arr = []
    sell23Arr = []
    sell3Arr = []
    segSellArr = []
    for r in records:
        if r.subType == 'buy1':
            buy1Arr.append(r.code)
        elif r.subType == 'buy2':
            buy2Arr.append(r.code)
        elif r.subType == 'buy23':
            buy23Arr.append(r.code)
        elif r.subType == 'buy3':
            buy3Arr.append(r.code)
        elif r.subType == 'seg_buy':
            segBuyArr.append(r.code)
        elif r.subType == 'sell1':
            sell1Arr.append(r.code)
        elif r.subType == 'sell2':
            sell2Arr.append(r.code)
        elif r.subType == 'sell3':
            sell3Arr.append(r.code)
        elif r.subType == 'seg_sell':
            segSellArr.append(r.code)
        elif r.subType == 'sell23':
            sell23Arr.append(r.code)
    dict = {'buy1': buy1Arr, 'buy2': buy2Arr, 'buy3': buy3Arr, 'buy23': buy23Arr, 'sell1': sell1Arr, 'sell2': sell2Arr,
            'sell3': sell3Arr, 'sell23': sell23Arr}
    print('dict:', dict)
    requestPush('buying', dict)


def pushStocks():
    d = getCurrentDate()
    records = get_day_record(d)
    buy1Arr = []
    buy2Arr = []
    buy23Arr = []
    buy3Arr = []
    segBuyArr = []
    sell1Arr = []
    sell2Arr = []
    sell23Arr = []
    sell3Arr = []
    segSellArr = []
    for r in records:
        if r.subType == 'buy1':
            buy1Arr.append(r.code)
        elif r.subType == 'buy2':
            buy2Arr.append(r.code)
        elif r.subType == 'buy23':
            buy23Arr.append(r.code)
        elif r.subType == 'buy3':
            buy3Arr.append(r.code)
        elif r.subType == 'seg_buy':
            segBuyArr.append(r.code)
        elif r.subType == 'sell1':
            sell1Arr.append(r.code)
        elif r.subType == 'sell2':
            sell2Arr.append(r.code)
        elif r.subType == 'sell3':
            sell3Arr.append(r.code)
        elif r.subType == 'seg_sell':
            segSellArr.append(r.code)
        elif r.subType == 'sell23':
            sell23Arr.append(r.code)
    dict = {'buy1': buy1Arr, 'buy2': buy2Arr, 'buy3': buy3Arr, 'buy23': buy23Arr, 'sell1': sell1Arr, 'sell2': sell2Arr,
            'sell3': sell3Arr, 'sell23': sell23Arr}
    print('dict:', dict)
    requestPush('buying', dict)


def requestPush(title, dict2):
    send_qq_mail(title,str(dict2))

def pick_pz_auto():
    print('pick_pz_auto triggered')
    tsds = TSDataSource()
    cur_date = tsds.getCurrentDate2()
    dateArr = [cur_date]
    for date in dateArr:
        print('processing:', date)
        # cal_stock_rise(tsds.formatDateDB(date))
        next_date = tsds.formatDateDB(tsds.getNextTradeDate(date))
        filter_freq_buy_stocks(date=tsds.formatDateDB(date), freq='1min', next_date=next_date, isReal=True)

if __name__ == '__main__':

    scheduler = BlockingScheduler()

    # before_trading()
    #after_trading()

    scheduler.add_job(pick_pz_auto,
                      trigger='interval',
                      minutes=2)




    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
