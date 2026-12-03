import os

from apscheduler.schedulers.blocking import BlockingScheduler

from YQTrader import ESTraderMasterSina11
from YQBCTool import cal_seg_bc
from ts_data_source import TSDataSource

from YQQHTSELL import check_hold_stocks_should_sell
from push.push_mail import send_qq_mail

from db.basic.TwoLevelUniverseyqModel import get_universe_day_stock_list

#buy3 rise >5
#pzh T
#holding sell

from YQQHTBUY import filter_freq_buy_stocks

from db.basic.TradeSignalDayRecordModel import get_trade_signal_day_record

from YQQJT2 import  filter_new_zs_date
def trading_pz():
    print('trading_pz')


def yq_auto_daily_sell_check():
    try:
        tsds = TSDataSource()
        if tsds.isAOpen():
            curDate = tsds.getCurrentDate()
            check_hold_stocks_should_sell(date=curDate,isDailySell=True)
    except Exception as e:
        print(e)


def yq_auto_trade():
    tsds = TSDataSource()
    if tsds.isAOpen():
        curDate = tsds.getCurrentDate()
        try:
            tradingMaster()
        except Exception as e:
            print(e)
        try:
            check_hold_stocks_should_sell(date=curDate,isDailySell=False)
        except Exception as e:
            print(e)

def yq_auto_trade2():
    tsds = TSDataSource()
    if tsds.isAOpen():
        curDate = tsds.getCurrentDate2()
        nextDate = tsds.getNextTradeDate(curDate)
        preTradeDate = tsds.getPreTradeDate(curDate)
        try:
            send_qq_mail('PZ','FILTER START..')
            filter_new_zs_date(curDate, tsds.formatDateDB(preTradeDate), tsds.formatDateDB(nextDate), 'real')
            push_daily_buy_signal_stocks(date=tsds.formatDateDB(curDate))
            send_qq_mail('PZ', 'FILTER END..')
        except Exception as e:
            send_qq_mail('PZ', 'FILTER ERROR..')
            print(e)

def push_daily_buy_signal_stocks(date):
    sc = get_universe_day_stock_list(date=date,filterMode='real',l1freq='60min')
    totalArr = []
    for c in sc:
        dict = {}
        dict['code'] = c.code
        dict['supportPrice'] = c.supportPrice
        totalArr.append(dict)
    requestPush('BUY SIGNAL STOCKS',str(totalArr))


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


def requestPush(title, dict2):
    send_qq_mail(title,str(dict2))


if __name__ == '__main__':
    # push_trade_signal()
    scheduler = BlockingScheduler()
    scheduler.add_job(yq_auto_daily_sell_check,
                      trigger='cron',
                      hour=14,
                      minute=45)

    scheduler.add_job(yq_auto_trade,
                      trigger='cron',
                      hour='9-15',
                      minute='*/5')

    scheduler.add_job(yq_auto_trade2,
                      trigger='cron',
                      hour='9-15',
                      minute='*/20')
    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

