from datetime import date
from db.common.base import  *
from db.basic.MACDDayRecord import MACDDayRecord
from sqlalchemy import and_

def add_macd_stock(code,date,freq,type):
    session = session_factory()
    s1 = MACDDayRecord(code=str(code),date=str(date),freq=str(freq),type=str(type))
    session.add(s1)
    session.commit()
    session.close()

def get_stock_zs(code,date):
    session = session_factory()
    people_query = session.query(MACDDayRecord).filter(and_(MACDDayRecord.code == code,MACDDayRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_zs_day_list(date):
    session = session_factory()
    people_query = session.query(MACDDayRecord).filter(and_(MACDDayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_zs(code,date,freq):
    session = session_factory()
    session.query(MACDDayRecord).filter(and_(MACDDayRecord.code == code,MACDDayRecord.date == date,MACDDayRecord.freq == freq)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass