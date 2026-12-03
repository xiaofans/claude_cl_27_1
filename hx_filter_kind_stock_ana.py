from  hx_auto_2 import download_filter_kind_stock
from ts_data_source import TSDataSource
from db.basic.FilterKindStockModel import *
from ESHangYe import ESHangYe

def filter_stocks(filterDate,filterRangeCount):
    tsds = TSDataSource()
    dateArr = tsds.getTradeDateCount(filterDate,filterRangeCount)
    for date in dateArr:
        download_filter_kind_stock(tsds.formatDateDB(date),filterDate,'30min','buy3')

def filter_state_stocks(preDate,date):
    pre_total_arr = []
    pre_stock_arr = get_filter_lind_list(date=preDate, kind='not_grow', freq='60min', type='buy3')
    for s in pre_stock_arr:
        if s.code not in pre_total_arr:
            pre_total_arr.append(s.code)

    total_arr = []
    stock_arr = get_filter_lind_list(date=date, kind='growing', freq='60min', type='buy3')
    for s in stock_arr:
        if s.code not in total_arr:
            if s.code in pre_total_arr:
                total_arr.append(s.code)

    print(total_arr)

def filter_stocks_rise(date):
    tsds = TSDataSource()
    curDate = tsds.getCurrentDate()

    if curDate == date:
        total_arr = []
        stock_arr = get_filter_lind_list(date=date, kind='growed', freq='60min',type='buy3')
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
            else:
                down_count = down_count + 1
            total_rise = total_rise + sca[1]
        print('上涨：', up_count, '下降', down_count, '收益和：', total_rise)
    else:
        print('1')

if __name__ == '__main__':
    filter_state_stocks('2022-11-14','2022-11-15')
    # filter_stocks('20221114',60)
    # filter_stocks_rise('2022-11-16')