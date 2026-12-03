import datetime
import time

from db.basic.SignalDayStockInfoModel import get_signal_day_stock_list
from hx_auto_2 import t1_quick
from hx_auto_2 import tickRun_quick as stockQuickTickRun
from idea_xtfx_b3_1_class02 import B31
from idea_xtfx_b3_1_class02_f1 import B31F1 as B31S2F1
from idea_xtfx_b3_1_class03 import B31S3
from push.push_mail import send_qq_mail
from ts_data_source import TSDataSource
from ESTraderMasterSinaS3 import ESTraderMasterSinaS3
from idea_xtfx_b3_1_kind_classify import classify_signal_stock
from hx_filter_kind_stock import filter_stocks_multi_process_v2
from hx_filter_kind_stock import recommend_dialy_stock
from hx_filter_kind_stock import filter_macd_gloden_multi_process_v2
from apscheduler.schedulers.blocking import BlockingScheduler
from hx_filter_kind_stock import update_stock_universe_gx
from chatgpt_sort import ChatGPTSort
from hx_v_filter import filter_v_filter
import os
from TwoLevelFilterStockQuick import TwoLevelFilterStockQuick
from py_ts5 import cal_t1
from py_ts5 import find_1min_buy23
from YQQJT4 import filter_new_zs_date
from YQQJT2 import push_hx_day_stock_list2
from db.basic.TwoLevelUniverseModel2 import get_universe_day_stock_list
from hx_filter_tranfer_stock_quick import filter_daily_stocks

from db.basic.TwoLevelUniverseyqModel import get_universe_day_stock_list as yq_s



def tick_quick_find_stocks(date):
    startTime = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    requestPush('START','start finding stocks:'+startTime)
    tsds = TSDataSource()
    #date = tsds.getCurrentDate2()
    #date='20220422'
    date_db = tsds.formatDateDB(date)

    # 股票
    stockQuickTickRun(date)

    endTime = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    requestPush('END', 'end finding stocks:'+endTime)

    # filter_stocks_m(date)
    # # filter_stocks_m2(date_db)
    # # tick_daily_stock(date_db)
    # pre_trade_date = tsds.formatDateDB(tsds.getPreTradeDate(date))
    # next_trade_date = tsds.formatDateDB(tsds.getNextTradeDate(date))
    # requestPush('START', 'start finding stocks3')
    # filter_new_zs_date(date=date,pre_trade_date=pre_trade_date,next_trade_date=next_trade_date,filter_mode='daily')
    # requestPush('START', 'end finding stocks3')
    # push_daily_stocks(date=date_db)
    # push_hx_day_stock_list2(date=date_db)


def tick_quick_find_stocks_auto():
    tsds = TSDataSource()
    date = tsds.getNextTradeDate(tsds.getCurrentDate2())
    tick_quick_find_stocks(date)

def push_daily_stocks(date):
    stock_list = yq_s(date=date,filterMode='daily',l1freq='60min')
    totalArr = []
    for s in stock_list:
        s_d = {}
        s_d['code'] = s.code
        s_d['l1type'] = s.l1type
        totalArr.append(s_d)
    requestPush('=========='+date+'=============',totalArr)


def filter_stocks_m2(data_db):
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='D', freq_l2='60min')
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='D', freq_l2='30min')
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='D', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='D', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='60min', freq_l2='30min')
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='60min', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='60min', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='30min', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy3', type_l2='buy1', freq_l1='30min', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='D', freq_l2='60min')
    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='D', freq_l2='30min')
    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='D', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='D', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='60min', freq_l2='30min')
    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='60min', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='60min', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='30min', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy2', type_l2='buy1', freq_l1='30min', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='D', freq_l2='60min')
    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='D', freq_l2='30min')
    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='D', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='D', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='60min', freq_l2='30min')
    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='60min', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='60min', freq_l2='5min')

    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='30min', freq_l2='15min')
    cal_t1(date=data_db, type_l1='buy1', type_l2='buy1', freq_l1='30min', freq_l2='5min')

    find_1min_buy23(date=data_db)

def filter_stocks_m(date):
    tsds = TSDataSource()
    data_db = tsds.formatDateDB(date)
    requestPush('START', 'start finding stocks2')
    filter_daily_stocks(data_db)
    requestPush('END', 'end finding stocks2')

    # filter_stocks_type_freq(date, 'buy3', '60min')
    # filter_stocks_type_freq(date,'buy3','30min')
    # filter_stocks_type_freq(date, 'buy3', 'D')
    #
    #
    #
    # filter_stocks_type_freq(date, 'buy2', 'D')
    # filter_stocks_type_freq(date, 'buy2', '60min')
    # filter_stocks_type_freq(date, 'buy2', '30min')
    #
    #
    # filter_stocks_type_freq(date, 'buy1', 'D')
    # filter_stocks_type_freq(date, 'buy1', '60min')
    # filter_stocks_type_freq(date, 'buy1', '30min')
    #
    # filter_stocks_type_freq(date, 'seg_buy', 'D')
    # filter_stocks_type_freq(date, 'seg_buy', '60min')
    # filter_stocks_type_freq(date, 'seg_buy', '30min')

    # update_stock_universe_gx(data_db)



def filter_stocks_type_freq(date,type,freq):
    # tsds = TSDataSource()
    # date_db = tsds.formatDateDB(date)
    filter_count = 99
    if freq == 'D':
        filter_count = 252
    elif freq == '60min':
        filter_count = 126
    filter_stocks_multi_process_v2(date, filter_count, freq, type)

def tick_daily_stock(date_db):
    time.sleep(5)
    b31 = B31(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_JY' + date_db, str(total_idea_31_arr))


    time.sleep(5)
    b31 = B31S2F1(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_F1_JY', str(total_idea_31_arr))

    time.sleep(5)
    b31 = B31S3(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_S3_JY', str(total_idea_31_arr))


    classify_signal_stock(date_db,'5min','s3')


def tick_daily_stock_m8(date_db):
    tsds = TSDataSource()
    rank_stock = get_signal_day_stock_list(date_db,'5min','s2')
    for rs in rank_stock:
        t1_quick([rs.code],tsds.formatDateTS(rs.date))


def requestPush(title, dict2):
    send_qq_mail(title,str(dict2))



def generateStockRankToDB(dateArr,freq,type):
    es7 = ESTraderMasterSinaS3(False)
    for date in dateArr:
        es7.rank_stock_to_db(date,freq,type)

def test():
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20220501','20220630')
    print(dateArr)
    # se2f1 = ESTraderMasterSinaS3(False)
    for date in dateArr:
        date = tsds.formatDateDB(date)
        # b31 = B31S3(date, '5min', '1min')
        # total_idea_31_arr = b31.filter_last_freq_zs(date, '5min', '1min')
        # requestPush('IDEA_31_JY_5MIN_1MIN_S3 ' + date+' ', str(total_idea_31_arr))

        # se2f1.rank_stock_to_db(date,'5min','s3')
        # tick_daily_stock(date)
        classify_signal_stock(date,'5min','s3')

def trigger_auto():
    scheduler = BlockingScheduler()
    # tick_find_stocks()
    # tick_daily_stock_more('2022-10-26')
    scheduler.add_job(tick_quick_find_stocks_auto,
                      trigger='cron',
                      hour=19,
                      minute=35)

    # scheduler.add_job(tick_quick_find_stocks_auto,
    #                   trigger='cron',
    #                   hour=2,
    #                   minute=11)

    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

if __name__ == '__main__':
    # trigger_auto()
    date = '20250218'
    tick_quick_find_stocks(date)
    # filter_stocks_m2('2023-09-11')


    #tsds = TSDataSource()
    #dateArr = reversed(tsds.getTradeDate('20231201', '20231231').tolist())
    # dateArr = ['20231228']
    #print(dateArr)
    #for date in dateArr:
     #   filter_stocks_m(date)
        # filter_daily_stocks(tsds.formatDateDB(date))