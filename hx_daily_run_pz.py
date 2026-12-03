import os

from apscheduler.schedulers.blocking import BlockingScheduler

from db.basic.FilterKindStockModel import *
from push.push_mail import send_qq_mail
from ts_data_source import TSDataSource
from ESHangYe import ESHangYe
from ts_hx_finder_c1 import buy_sell
import talib as ta
from THandler import THandler
from hx_filter_kind_stock import check_shoud_sell
from hx_filter_kind_stock import get_holding
from YQTrader import ESTraderMasterSina11
from YQBCTool import cal_seg_bc


#buy3 rise >5
#pzh T
#holding sell

def trading_pz():
    print('trading_pz')


def push_trade_signal():
    es11 = ESTraderMasterSina11(True)
    holds = es11.getCurrenHoldStocks()
    tsds = TSDataSource()
    cur_date = tsds.getCurrentDate()
    for h in holds:
        code = h['code']
        bc_dict,buy_list = cal_seg_bc(code=code,date=cur_date,freq='1min',count=0,isReal=True)
        requestPush(code+":TRADE SIGNAL:",str(bc_dict)+'|'+str(buy_list))


def filter_high_rise_stock():
    print('filter_high_rise_stock')
    high_rise_code_arr = []
    tsds = TSDataSource()
    date = tsds.getCurrentDate()
    freq='60min'
    type='buy3'
    if True:
        total_arr = []
        stock_arr = get_filter_lind_list(date=date, kind='not_grow', freq=freq, type=type)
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
                if sca[1] > 5:
                    high_rise_code_arr.append(sca[0])
            else:
                down_count = down_count + 1
            total_rise = total_rise + sca[1]
        print('上涨：', up_count, '下降', down_count, '收益和：', total_rise)
    else:
        print('1')
    print(high_rise_code_arr)
    requestPush('high_rise_stock:',high_rise_code_arr)

def pzh_stock_t():
    print('pzh_stock_t')
    thandler = THandler()
    thandler.get_stock_data()

def check_hoding_stocks_sell():
    print('check_hoding_stocks_sell')
    sell_info_dict = check_shoud_sell(get_holding())
    requestPush('holding_stocks_shold_sell:',sell_info_dict)


def requestPush(title, dict2):
    send_qq_mail(title,str(dict2))




if __name__ == '__main__':
    push_trade_signal()
    scheduler = BlockingScheduler()
    scheduler.add_job(push_trade_signal,
                      trigger='cron',
                      hour='9-15',
                      minute='*/5')
    # scheduler.add_job(check_hoding_stocks_sell,
    #                   trigger='cron',
    #                   hour='9-15',
    #                   minute='*/30')
    # scheduler.add_job(pzh_stock_t,
    #                   trigger='cron',
    #                   hour='9-15',
    #                   minute='*/1')

    # scheduler.add_job(trading_pz,
    #                   trigger='cron',
    #                   hour='16-17',
    #                   minute='*/1')

    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

