import datetime
import os
import time

from apscheduler.schedulers.blocking import BlockingScheduler

from hx_auto_2 import download_candidate_stock_date_diff_multi_process
from hx_auto_2 import tickRun as stockTickRun
#from idea_xtfx_3 import filter_last_5min_zs
from idea_xtfx_b3_1_class02 import B31
from idea_xtfx_b3_1_class02_f1 import B31F1 as B31S2F1
from idea_xtfx_b3_1_class03 import B31S3

from push.push_mail import send_qq_mail
from ts_data_source import TSDataSource
from hx_filter_kind_stock import filter_stocks_multi_process_v2
from hx_filter_kind_stock import recommend_dialy_stock
from idea_xtfx_b3_1_kind_classify import classify_signal_stock
from hx_filter_kind_stock import update_stock_universe_gx
from hx_filter_kind_stock import filter_macd_gloden_multi_process_v2


def tick_find_stocks():
    startTime = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    requestPush('START','start finding stocks:'+startTime)
    tsds = TSDataSource()
    date = tsds.getCurrentDate2()
    # date='20221021'
    date_db = tsds.formatDateDB(date)
    # 股票
    stockTickRun(date)
    time.sleep(60)

    # try:
    #    download_candidate_stock_date_diff_multi_process(date)
    # except Exception as e:
    #    print(e)

    endTime = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    requestPush('END', 'end finding stocks:'+endTime)


    filter_stocks_m(date)


    # tick_daily_stock(date_db)

def filter_stocks_m(date):
    tsds = TSDataSource()
    data_db = tsds.formatDateDB(date)

    filter_stocks_type_freq(date, 'buy3', '60min')
    filter_stocks_type_freq(date, 'buy3', '30min')
    filter_stocks_type_freq(date, 'buy3', '15min')
    filter_stocks_type_freq(date, 'buy3', '5min')
    filter_stocks_type_freq(date, 'buy3', 'D')

    filter_macd_gloden_multi_process_v2(date=data_db, freq='60min', type='buy3')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='30min', type='buy3')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='15min', type='buy3')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='5min', type='buy3')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='D', type='buy3')

    filter_stocks_type_freq(date, 'buy2', 'D')
    filter_stocks_type_freq(date, 'buy2', '60min')
    filter_stocks_type_freq(date, 'buy2', '30min')
    filter_stocks_type_freq(date, 'buy2', '15min')
    filter_stocks_type_freq(date, 'buy2', '5min')

    filter_macd_gloden_multi_process_v2(date=data_db, freq='60min', type='buy2')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='30min', type='buy2')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='15min', type='buy2')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='5min', type='buy2')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='D', type='buy2')

    filter_stocks_type_freq(date, 'buy1', 'D')
    filter_stocks_type_freq(date, 'buy1', '60min')
    filter_stocks_type_freq(date, 'buy1', '30min')
    filter_stocks_type_freq(date, 'buy1', '15min')
    filter_stocks_type_freq(date, 'buy1', '5min')

    filter_macd_gloden_multi_process_v2(date=data_db, freq='60min', type='buy1')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='30min', type='buy1')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='15min', type='buy1')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='5min', type='buy1')
    filter_macd_gloden_multi_process_v2(date=data_db, freq='D', type='buy1')

    update_stock_universe_gx(data_db)

def filter_stocks_type_freq(date,type,freq):
    tsds = TSDataSource()
    date_db = tsds.formatDateDB(date)
    filter_stocks_multi_process_v2(date, 60, freq, type)
    recommend_daily_stock_arr_1 = recommend_dialy_stock(date_db, freq, type)
    requestPush(date_db + freq+'_'+type, recommend_daily_stock_arr_1)



def tick_daily_stock(date_db):
    time.sleep(5)
    b31 = B31(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_JY', str(total_idea_31_arr))


    time.sleep(5)
    b31 = B31S2F1(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_F1_JY', str(total_idea_31_arr))

    time.sleep(5)
    b31 = B31S3(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_S3_JY', str(total_idea_31_arr))


    classify_signal_stock(date_db,'5min','s3')









def requestPush(title, dict2):
    send_qq_mail(title,str(dict2))




if __name__ == '__main__':
    scheduler = BlockingScheduler()
    # tick_find_stocks()
    # tick_daily_stock_more('2022-10-26')
    scheduler.add_job(tick_find_stocks,
                      trigger='cron',
                      hour=2,
                      minute=30)



    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

