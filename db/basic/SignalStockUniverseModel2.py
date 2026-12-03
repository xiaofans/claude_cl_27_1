from datetime import date
from db.common.base import  *
from db.basic.SignalStockUniverse import SignalStockUniverse
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,type,freq,stime,growType):
    session = session_factory()
    s1 = SignalStockUniverse(code=code,date=date,type=type,freq=freq,stime=stime,growType=growType)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list(date):
    session = session_factory()
    people_query = session.query(SignalStockUniverse).filter(
        and_(SignalStockUniverse.date == date))
    session.close()
    return people_query.all()



def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(SignalStockUniverse).filter(
        and_(SignalStockUniverse.date == date))
    session.close()
    return people_query.all()



def get_universe_day_stock_info(date,code):
    session = session_factory()
    people_query = session.query(SignalStockUniverse).filter(
        and_(SignalStockUniverse.date == date,SignalStockUniverse.code == code))
    session.close()
    return people_query.all()






def remove_universe_stock(code,date):
    session = session_factory()
    session.query(SignalStockUniverse).filter(and_(SignalStockUniverse.code == code,SignalStockUniverse.date == date)).delete()
    session.commit()

def remove_universe_stock2(code,date,freq,type,stime,growType):
    session = session_factory()
    session.query(SignalStockUniverse).filter(and_(SignalStockUniverse.code == code,
                                                      SignalStockUniverse.date == date,
                                                      SignalStockUniverse.freq == freq,
                                                      SignalStockUniverse.type == type,
                                                      SignalStockUniverse.stime == stime,
                                                      SignalStockUniverse.growType == growType,
                                                      )).delete()
    session.commit()


if __name__ == "__main__":
   print('1')
