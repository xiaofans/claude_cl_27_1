from ts_hx_finder import buy_sell
from ts_data_source import TSDataSource
def test():
    tsds = TSDataSource()
    date='20220624'
    code='600834.SH'
    freq = '30min'
    df = tsds.getStockInfoFreq(code,tsds.getStartByEdate2(date,100),date,freq)
    print(df)
    print('1')
    buy_sell(code,tsds.formatDateDB(date),df,freq)

test()