from datetime import date
from db.common.base import  *
from db.basic.StrengthDayStockInfo import StrengthDayStockInfo
from sqlalchemy import and_,text

def create_strength_day_stock_info(code,date,weak):
    session = session_factory()
    s1 = StrengthDayStockInfo(code=code,date=date,weak=weak)
    session.add(s1)
    session.commit()
    session.close()


def get_strength_day_stock_list(date):
    session = session_factory()
    people_query = session.query(StrengthDayStockInfo).filter(
        and_(StrengthDayStockInfo.date == date))
    session.close()
    return people_query.all()



def get_strength_day_stock_info(code,date):
    session = session_factory()
    people_query = session.query(StrengthDayStockInfo).filter(
        and_(StrengthDayStockInfo.code == code,StrengthDayStockInfo.date == date))
    session.close()
    return people_query.all()


if __name__ == "__main__":
   print('1')
