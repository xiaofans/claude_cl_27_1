from datetime import date
from db.common.base import  *
from db.basic.StockMACDUniverse import StockMACDUniverse
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func


def create_stock_macd_universe_item(code,date,freq,type,stopLossPrice,gxrank,expectReturn,maxLossRate,isMock):
    session = session_factory()
    s1 = StockMACDUniverse(code=code,date=date,freq=freq,type=type,stopLossPrice=stopLossPrice,gxrank=gxrank,expectReturn=expectReturn,maxLossRate=maxLossRate,isMock=isMock)
    session.add(s1)
    session.commit()
    session.close()


def get_universe_day_stock_macd_list(date,freq,type):
    session = session_factory()
    people_query = session.query(StockMACDUniverse).filter(
        and_(StockMACDUniverse.date == date,StockMACDUniverse.freq == freq,StockMACDUniverse.type == type))
    session.close()
    return people_query.all()

def get_universe_day_stock_macd_list2(date):
    session = session_factory()
    people_query = session.query(StockMACDUniverse).filter(
        and_(StockMACDUniverse.date == date)).order_by(func.cast(StockMACDUniverse.gxrank, Integer))
    session.close()
    return people_query.all()


def get_signal_universe_stock_info(code,freq,date):
    session = session_factory()
    people_query = session.query(StockMACDUniverse).filter(
        and_(StockMACDUniverse.code == code,StockMACDUniverse.date == date,StockMACDUniverse.freq == freq))
    session.close()
    return people_query.all()


def get_signal_universe_stock_info2(code,date):
    session = session_factory()
    people_query = session.query(StockMACDUniverse).filter(
        and_(StockMACDUniverse.code == code,StockMACDUniverse.date == date))
    session.close()
    return people_query.all()

def remove_universe_macd_stock(code,freq,date):
    session = session_factory()
    session.query(StockMACDUniverse).filter(and_(StockMACDUniverse.code == code,StockMACDUniverse.date == date,StockMACDUniverse.freq == freq)).delete()
    session.commit()
    session.close()




if __name__ == "__main__":
   print('1')
