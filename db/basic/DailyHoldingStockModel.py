from datetime import date
from db.common.base import  *
from db.basic.DailyHoldingStock import DailyHoldingStock
from sqlalchemy import and_
def create_day_record(code,date,suppPrice,type):
    session = session_factory()
    s1 = DailyHoldingStock(code=code,date=date,suppPrice=suppPrice,type=type)
    session.add(s1)
    session.commit()
    session.close()

def get_day_record(date):
    print('date:',date)
    session = session_factory()
    people_query = session.query(DailyHoldingStock).filter(DailyHoldingStock.date == date)
    session.close()
    return people_query.all()

def get_day_record2(date,code):
    session = session_factory()
    people_query = session.query(DailyHoldingStock).filter(and_(DailyHoldingStock.code == code,DailyHoldingStock.date == date))
    session.close()
    return people_query.all()


def get_stock_record_info(code):
    session = session_factory()
    people_query = session.query(DailyHoldingStock).filter(and_(DailyHoldingStock.code == code))
    session.close()
    return people_query.all()


def delete_stock_record(code):
    session = session_factory()
    session.query(DailyHoldingStock).filter(and_(DailyHoldingStock.code == code)).delete()
    session.commit()

def delete_daily_holding_stock(date):
    session = session_factory()
    session.query(DailyHoldingStock).filter(and_(DailyHoldingStock.date == date)).delete()
    session.commit()


if __name__ == "__main__":
  pass
