from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockSignal import TwoLevelStockSignal
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,type,freql1,freql2,zstrendl2,linetrendl2,l1date):
    session = session_factory()
    s1 = TwoLevelStockSignal(code=code,date=date,type=type,freql1=freql1,freql2=freql2,zstrendl2=zstrendl2,linetrendl2=linetrendl2,l1date=l1date)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockSignal).filter(
        and_(TwoLevelStockSignal.date == date))
    session.close()
    return people_query.all()

def get_universe_day_stock_list3(date,code):
    session = session_factory()
    people_query = session.query(TwoLevelStockSignal).filter(
        and_(TwoLevelStockSignal.date == date,TwoLevelStockSignal.code == code))
    session.close()
    return people_query.all()




def remove_universe_stock(code,date):
    session = session_factory()
    session.query(TwoLevelStockSignal).filter(and_(TwoLevelStockSignal.code == code,TwoLevelStockSignal.date == date)).delete()
    session.commit()




if __name__ == "__main__":
   print('1')
