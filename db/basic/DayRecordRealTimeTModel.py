from datetime import date
from db.common.base import  *
from db.basic.DayRecordRealTimeT import DayRecordRealTimeT
from sqlalchemy import and_,text
def create_day_record(code,date,type,subType,freq,weiInfo):
    session = session_factory()
    s1 = DayRecordRealTimeT(code=code,date=date,type=type,subType= subType,freq=freq,weiInfo=weiInfo,remark='')
    session.add(s1)
    session.commit()
    session.close()

def get_day_record(date):
    session = session_factory()
    people_query = session.query(DayRecordRealTimeT).filter(DayRecordRealTimeT.date == date)
    session.close()
    return people_query.all()


def get_day_record3(date,type):
    session = session_factory()
    people_query = session.query(DayRecordRealTimeT).filter(and_(DayRecordRealTimeT.type == type,DayRecordRealTimeT.date == date))
    session.close()
    return people_query.all()


def get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(DayRecordRealTimeT).filter(and_(DayRecordRealTimeT.type == type,DayRecordRealTimeT.subType == subType,DayRecordRealTimeT.date == date))
    session.close()
    return people_query.all()


def get_sell_code_date(date):
    session = session_factory()
    people_query = session.query(DayRecordRealTimeT).filter(
        and_(DayRecordRealTimeT.date == date, DayRecordRealTimeT.type == 'sell'))
    session.close()
    return people_query.all()


def delete_stock(code,date):
    session = session_factory()
    session.delete(DayRecordRealTimeT)
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031','2021-06-04','sell','sell3')
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(f'{s.date} ')
