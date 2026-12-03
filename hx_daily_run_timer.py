import datetime
import os
import time

from apscheduler.schedulers.blocking import BlockingScheduler

from hx_auto_2 import download_candidate_stock_date_diff_multi_process
from hx_auto_2 import tickRun as stockTickRun
#from idea_xtfx_3 import filter_last_5min_zs
from idea_xtfx_b3_1_class02 import B31
from idea_xtfx_3_class import B21
from push.push_mail import send_qq_mail
from ts_data_source import TSDataSource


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

    try:
       download_candidate_stock_date_diff_multi_process(date)
    except Exception as e:
       print(e)

    endTime = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    requestPush('END', 'end finding stocks:'+endTime)

    tick_daily_stock(date_db)




def tick_daily_stock(date_db):
    # time.sleep(60)
    # b21 = B21(date_db,'5min','1min')
    # total_idea_5_arr = b21.filter_last_5min_zs(date_db, '5min', '1min')
    # requestPush('IDEA_5_JY', str(total_idea_5_arr))

    time.sleep(60)
    b31 = B31(date_db, '5min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '5min', '1min')
    requestPush('IDEA_31_JY', str(total_idea_31_arr))

    # tick_daily_stock_more(date_db)



def tick_daily_stock_more(date_db):
    time.sleep(60)
    b31 = B31(date_db, '15min', '1min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '15min', '1min')
    requestPush('IDEA_31_JY', str(total_idea_31_arr))

    time.sleep(60)
    b31 = B31(date_db, '30min', '5min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '30min', '5min')
    requestPush('IDEA_31_JY', str(total_idea_31_arr))

    time.sleep(60)
    b31 = B31(date_db, '60min', '15min')
    total_idea_31_arr = b31.filter_last_freq_zs(date_db, '60min', '15min')
    requestPush('IDEA_31_JY', str(total_idea_31_arr))

def requestPush(title, dict2):
    send_qq_mail(title,str(dict2))




if __name__ == '__main__':
    scheduler = BlockingScheduler()
    # tick_find_stocks()
    # tick_daily_stock_more('2022-10-26')
    scheduler.add_job(tick_find_stocks,
                      trigger='cron',
                      hour=0,
                      minute=6)



    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

