from db.basic.StockModel import *
from ts_data_source import TSDataSource
import time

def update_stock_names():
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    for s in stocks:
        try:
            sname = tsds.getStockName(s)
            print('scode', s, 'sname', sname)
            create_stock(code=s,name=sname,hangye='')
            time.sleep(1)
        except Exception as e:
            print(e)

if __name__ == "__main__":
    update_stock_names()