from datetime import date
from db.common.base import  *
from db.basic.StockUniverse import StockUniverse
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,freq,type,stopLossPrice,gxrank,expectReturn,maxLossRate):
    session = session_factory()
    s1 = StockUniverse(code=code,date=date,freq=freq,type=type,stopLossPrice=stopLossPrice,gxrank=gxrank,expectReturn=expectReturn,maxLossRate=maxLossRate)
    session.add(s1)
    session.commit()
    session.close()


def get_universe_day_stock_list(date,freq,type):
    session = session_factory()
    people_query = session.query(StockUniverse).filter(
        and_(StockUniverse.date == date,StockUniverse.freq == freq,StockUniverse.type == type))
    session.close()
    return people_query.all()


def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(StockUniverse).filter(
        and_(StockUniverse.date == date)).order_by(func.cast(StockUniverse.gxrank, Integer))
    session.close()
    return people_query.all()


# def get_universe_day_stock_list2(date):
#     session = session_factory()
#     people_query = session.query(StockUniverse).filter(
#         and_(StockUniverse.date == date))
#     session.close()
#     return people_query.all()

def get_signal_universe_stock_info(code,freq,date):
    session = session_factory()
    people_query = session.query(StockUniverse).filter(
        and_(StockUniverse.code == code,StockUniverse.date == date,StockUniverse.freq == freq))
    session.close()
    return people_query.all()

def remove_universe_stock(code,freq,date):
    session = session_factory()
    session.query(StockUniverse).filter(and_(StockUniverse.code == code,StockUniverse.date == date,StockUniverse.freq == freq)).delete()
    session.commit()

def update_universe_stock(sid,gxrank):
    session = session_factory()
    session.query(StockUniverse).filter(
        and_(StockUniverse.id == sid)).update({'gxrank':gxrank})
    session.commit()

def update_universe_stock2(code,gxrank):
    session = session_factory()
    session.query(StockUniverse).filter(
        and_(StockUniverse.code == code)).update({'gxrank':gxrank})
    session.commit()


if __name__ == "__main__":
   print('1')
