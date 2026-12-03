from datetime import date
from db.common.base import  *
from db.basic.VDaysStockUniverse import VDaysStockUniverse
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,name,date):
    session = session_factory()
    s1 = VDaysStockUniverse(code=code,date=date,name=name)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(VDaysStockUniverse).filter(
        and_(VDaysStockUniverse.date == date))
    session.close()
    return people_query.all()






def remove_universe_stock(code,date):
    session = session_factory()
    session.query(VDaysStockUniverse).filter(and_(VDaysStockUniverse.code == code,VDaysStockUniverse.date == date)).delete()
    session.commit()




if __name__ == "__main__":
   print('1')
