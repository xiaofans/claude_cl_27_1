from hx_daily_run_timer import  *

from ts_data_source import TSDataSource
if __name__ == '__main__':
   tsds = TSDataSource()
   tick_daily_stock(tsds.getCurrentDate())