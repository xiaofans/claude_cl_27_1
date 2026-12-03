from datetime import date
from db.common.base import  *
from db.basic.ESMDayRecord import ESMDayRecord
from sqlalchemy import and_
def create_day_record(code,date,type,subType):
    session = session_factory()
    s1 = ESMDayRecord(code=code,date=date,type=type,subType= subType,remark='')
    session.add(s1)
    session.commit()
    session.close()


def get_day_record(date):
    session = session_factory()
    people_query = session.query(ESMDayRecord).filter(ESMDayRecord.date == date)
    session.close()
    return people_query.all()

def get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(ESMDayRecord).filter(and_(ESMDayRecord.type == type,ESMDayRecord.subType == subType,ESMDayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock(code,date):
    session = session_factory()
    session.delete(ESMDayRecord)
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031','2021-06-04','sell','sell3')
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(f'{s.date} ')
