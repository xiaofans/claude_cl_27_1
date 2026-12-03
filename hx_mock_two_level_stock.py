from TwoLevelFilterStockIdea3 import filter_new_zs_stocks
from TwoLevelFilterStockIdea3 import filter_stocks_multiprocess
from ts_data_source import TSDataSource
from hx_filter_kind_stock import filter_stocks_multi_process_v2
import numpy as np


def mock_data(startDate,endDate):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate(startDate=startDate,endDate=endDate).tolist()
    dateArr.reverse()
    print('dateArr:',dateArr)
    for date in dateArr:
        print('||||||||||||||||||||||||||||||||||||||||||processing date:|||||||||||||||||||||||||||||||||||',date)
        date_db = tsds.formatDateDB(date)
        filter_stocks_multi_process_v2(filterDate=date,filterRangeCount=90,freq='30min',type='buy3')
        # filter_tl_data(date_db)
def filter_tl_data(date_db):
    # filter_stocks_multiprocess(date=date_db, freq_l1='60min', freq_l2='15min', type_l1='buy3', type_l2='buy1')
    filter_new_zs_stocks(date=date_db, freql2='15min')


if __name__ == '__main__':
    mock_data('20230101','20230630')
    # filter_tl_data('2023-06-02')