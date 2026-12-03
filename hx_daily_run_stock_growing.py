from hx_auto_2 import  t1_sell_loop


from ts_data_source import TSDataSource


from StockGrowth import  StockGrowth

def process_stock_growthing_date(date):
    st = StockGrowth()
    st.candidateStockList(60, date, 'buy1', '60min')
    st.candidateStockList(60, date, 'buy2', '60min')
    st.candidateStockList(60, date, 'buy3', '60min')



if __name__ == '__main__':
    tsds = TSDataSource()
    #date = tsds.getCurrentDate2()
    date='20220623'
    #process_hold_stock_sell_loop(date)
    process_stock_growthing_date(date)


