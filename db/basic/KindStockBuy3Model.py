from datetime import date
from db.common.base import  *
from db.basic.CLDayStockInfo import CLDayStockInfo
from sqlalchemy import and_,text

def create_cl_day_stock_info(code,date,freq,lines,pro_a,tails,others):
    session = session_factory()
    s1 = CLDayStockInfo(code=code,date=date,freq=freq,lines=lines,pro_a= pro_a,tails=tails,others=others)
    session.add(s1)
    session.commit()
    session.close()


def get_cl_day_stock_list(date,freq):
    session = session_factory()
    people_query = session.query(CLDayStockInfo).filter(
        and_(CLDayStockInfo.date == date,CLDayStockInfo.freq == freq))
    session.close()
    return people_query.all()

def get_cl_day_stock_info(code,freq,date):
    session = session_factory()
    people_query = session.query(CLDayStockInfo).filter(
        and_(CLDayStockInfo.code == code,CLDayStockInfo.date == date,CLDayStockInfo.freq == freq))
    session.close()
    return people_query.all()


if __name__ == "__main__":
   print('1')
