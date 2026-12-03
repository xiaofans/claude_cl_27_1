from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockUniverse import TwoLevelStockUniverse
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,l1date,l2date,l1freq,l2freq,l1type,l2type,l2SupportPrice,l2zszg,l2zszd,l2zsdd,l2zsgg,wfreq,wstate):
    session = session_factory()
    s1 = TwoLevelStockUniverse(code=code,date=date,l1date=l1date,l2date=l2date,l1freq=l1freq,l2freq=l2freq,l1type=l1type,l2type=l2type,l2SupportSprice=l2SupportPrice,l2zszg=l2zszg,l2zszd=l2zszd,l2zsdd=l2zsdd,l2zsgg=l2zsgg,wfreq=wfreq,wstate=wstate)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse).filter(
        and_(TwoLevelStockUniverse.date == date))
    session.close()
    return people_query.all()

def get_universe_day_stock_list3(date,wstate):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse).filter(
        and_(TwoLevelStockUniverse.date == date,TwoLevelStockUniverse.wstate == wstate))
    session.close()
    return people_query.all()






def remove_universe_stock(code,date):
    session = session_factory()
    session.query(TwoLevelStockUniverse).filter(and_(TwoLevelStockUniverse.code == code,TwoLevelStockUniverse.date == date)).delete()
    session.commit()




if __name__ == "__main__":
   print('1')
