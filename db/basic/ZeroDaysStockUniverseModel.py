from datetime import date
from db.common.base import  *
from db.basic.ZeroDaysStockUniverse import ZeroDaysStockUniverse
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,name,date,zerodays,startDate,endDate,freq,type):
    session = session_factory()
    s1 = ZeroDaysStockUniverse(code=code,date=date,name=name,zerodays=zerodays,startDate=startDate,endDate=endDate,freq=freq,type=type)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(ZeroDaysStockUniverse).filter(
        and_(ZeroDaysStockUniverse.date == date))
    session.close()
    return people_query.all()






def remove_universe_stock(code,date):
    session = session_factory()
    session.query(ZeroDaysStockUniverse).filter(and_(ZeroDaysStockUniverse.code == code,ZeroDaysStockUniverse.date == date)).delete()
    session.commit()

def update_universe_stock(sid,zerodays):
    session = session_factory()
    session.query(ZeroDaysStockUniverse).filter(
        and_(ZeroDaysStockUniverse.id == sid)).update({'zerodays':zerodays})
    session.commit()



if __name__ == "__main__":
   print('1')
