from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockUniverse3 import TwoLevelStockUniverse3
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,type,freq,l2signal,growType,growLineSize,growZSSize,featureText):
    session = session_factory()
    s1 = TwoLevelStockUniverse3(code=code,date=date,type=type,freq=freq,l2signal=l2signal,growType=growType,growLineSize=growLineSize,growZSSize=growZSSize,featureText=featureText)
    session.add(s1)
    session.commit()
    session.close()


def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse3).filter(
        and_(TwoLevelStockUniverse3.date == date))
    session.close()
    return people_query.all()

def get_universe_day_stock_list3(date,freq,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse3).filter(
        and_(TwoLevelStockUniverse3.date == date,TwoLevelStockUniverse3.type == type,TwoLevelStockUniverse3.freq == freq))
    session.close()
    return people_query.all()




def remove_universe_stock(code,date,freq,type):
    session = session_factory()
    session.query(TwoLevelStockUniverse3).filter(and_(TwoLevelStockUniverse3.code == code,TwoLevelStockUniverse3.date == date,TwoLevelStockUniverse3.freq == freq,TwoLevelStockUniverse3.type == type)).delete()
    session.commit()




if __name__ == "__main__":
   print('1')
