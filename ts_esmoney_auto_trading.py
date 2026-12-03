import os

from apscheduler.schedulers.blocking import BlockingScheduler

from ESTrader import ESTrader


def tick():
    print('!!!------gogogo-------make money--!!!')
    esTrader = ESTrader()
    esTrader.trade_day()


if __name__ == '__main__':
    scheduler = BlockingScheduler()
    scheduler.add_job(tick,
                      trigger='cron',
                      hour=12,
                      minute=50)
    print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass