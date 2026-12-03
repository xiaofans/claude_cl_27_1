from apscheduler.schedulers.blocking import BlockingScheduler
import datetime
import os
from ts_data_source import TSDataSource

class ESAutoTrader:

    def __init__(self):
        self.tsds = TSDataSource()


    def trading(self):
        #now_time = datetime.datetime.now()
        #print('now_time:',now_time)
        pass

    def start(self):
        current_date = self.tsds.getCurrentDate()
        zaopan_start = current_date+' 09:30:00'
        zaopan_end = current_date+' 11:30:00'

        wupan_start = current_date + ' 13:00:00'
        wupan_end = current_date + ' 15:00:00'

        scheduler = BlockingScheduler()
        scheduler.add_job(
            self.trading,
            trigger='interval',
            minutes=5,
            start_date=zaopan_start,
            end_date=zaopan_end,
        )

        scheduler.add_job(
            self.trading,
            trigger='interval',
            minutes=5,
            start_date=wupan_start,
            end_date=wupan_end,
        )
        print('Press Ctrl+{0} to exit'.format('Break' if os.name == 'nt' else 'C'))
        try:
            scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            pass
if __name__ == '__main__':
    esAutoTrader = ESAutoTrader()
    esAutoTrader.start()

