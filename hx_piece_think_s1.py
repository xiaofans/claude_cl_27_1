from db.basic.FilterKindStockModel import get_filter_stock_two_level_list3
from ts_data_source import TSDataSource
def get_single_stock(date,freq1,freq2,type1,type2):
    cursor = get_filter_stock_two_level_list3(date=date,freq1=freq1,freq2=freq2,type1=type1,type2=type2)
    stock_arr = []
    for c in cursor:
        if c.code not in stock_arr:
            stock_arr.append(c.code)
    return stock_arr


if __name__ == '__main__':
    tsds = TSDataSource()
    dateArr = tsds.getTradeDate('20230721','20230721')
    for date in dateArr:
        date_db = tsds.formatDateDB(date)
        stockArr = get_single_stock(date_db,freq1='60min',freq2='5min',type1='buy2',type2='buy1')
        print('date:',date_db,'stockArr:',stockArr)
