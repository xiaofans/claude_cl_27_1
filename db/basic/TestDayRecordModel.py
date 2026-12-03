from datetime import date
from db.common.base import  *
from db.basic.TestDayRecord import TestDayRecord
from sqlalchemy import and_
def create_day_record(code,date,type,subType,level):
    session = session_factory()
    s1 = TestDayRecord(code=code,date=date,type=type,subType= subType,level=level,remark='')
    session.add(s1)
    session.commit()
    session.close()


def get_day_record(date):
    session = session_factory()
    people_query = session.query(TestDayRecord).filter(TestDayRecord.date == date)
    session.close()
    return people_query.all()

def get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(TestDayRecord).filter(and_(TestDayRecord.type == type,TestDayRecord.subType == subType,TestDayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock(code,date):
    session = session_factory()
    session.delete(TestDayRecord)
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031','2021-06-04','sell','sell3')
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(f'{s.date} ')
