from datetime import date
from db.common.base import  session_factory
from db.basic.Stock import  Stock
from ts_data_source import TSDataSource
import time

def create_stock(code,name,hangye):
    session = session_factory()
    s1 = Stock(code=code,name=name,hangye=hangye)
    session.add(s1)
    session.commit()
    session.close()


def get_stocks():
    session = session_factory()
    people_query = session.query(Stock)
    session.close()
    return people_query.all()

def delete_stock(code):
    session = session_factory()
    people_query = session.delete(Stock)
    session.commit()


if __name__ == "__main__":
    tsds = TSDataSource()
    stocks = tsds.findAllStocks()
    for s in stocks:
        sName = tsds.getStockName(s)
        create_stock(s,sName,'')
        time.sleep(1)

