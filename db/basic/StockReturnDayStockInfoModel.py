from datetime import date
from db.common.base import  *
from db.basic.StockReturnDayStockInfo import StockReturnDayStockInfo
from sqlalchemy import and_,text

def create_stock_return_stock_kind_info(code,buydate,selldate,freq,kind,tradereturn):
    session = session_factory()
    s1 = StockReturnDayStockInfo(code=code,buydate=buydate,selldate=selldate,freq=freq,kind=kind,tradereturn=tradereturn)
    session.add(s1)
    session.commit()
    session.close()


def get_stock_return_all(kind):
    session = session_factory()
    people_query = session.query(StockReturnDayStockInfo).filter(
        and_(StockReturnDayStockInfo.kind == kind))
    session.close()
    return people_query.all()

def get_signal_day_stock_kind_list(date,freq,kind):
    session = session_factory()
    people_query = session.query(StockReturnDayStockInfo).filter(
        and_(StockReturnDayStockInfo.date == date,StockReturnDayStockInfo.freq == freq,StockReturnDayStockInfo.kind == kind))
    session.close()
    return people_query.all()



def get_signal_day_stock_kind_info(code,freq,date):
    session = session_factory()
    people_query = session.query(StockReturnDayStockInfo).filter(
        and_(StockReturnDayStockInfo.code == code,StockReturnDayStockInfo.date == date,StockReturnDayStockInfo.freq == freq))
    session.close()
    return people_query.all()


if __name__ == "__main__":
   print('1')
