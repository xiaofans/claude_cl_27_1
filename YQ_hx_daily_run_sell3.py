import os

from apscheduler.schedulers.blocking import BlockingScheduler

from YQTrader import ESTraderMasterSina11
from YQBCTool import cal_seg_bc
from ts_data_source import TSDataSource

from YQQHTSELL import check_hold_stocks_should_sell

#buy3 rise >5
#pzh T
#holding sell

def trading_pz():
    print('trading_pz')


def push_trade_signal():
    tsds = TSDataSource()
    curDate = tsds.getCurrentDate2()
    check_hold_stocks_should_sell(curDate)


if __name__ == '__main__':
    # push_trade_signal()
    scheduler = BlockingScheduler()
    scheduler.add_job(push_trade_signal,
                      trigger='cron',
                      hour='9-15',
                      minute='*/5')
    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass

