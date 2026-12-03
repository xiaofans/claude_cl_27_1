from datetime import date
from db_web.common.base import  *
from db_web.basic.WebDayRecord import WebDayRecord
from sqlalchemy import and_,text
def web_create_day_record(code,date,type,subType,freq,weiInfo):
    session = session_factory()
    s1 = WebDayRecord(code=code,date=date,type=type,subType= subType,freq=freq,weiInfo=weiInfo,remark='')
    session.add(s1)
    session.commit()
    session.close()


def web_get_day_record(date):
    session = session_factory()
    people_query = session.query(WebDayRecord).filter(WebDayRecord.date == date)
    session.close()
    return people_query.all()


def web_get_day_record3(date,type):
    session = session_factory()
    people_query = session.query(WebDayRecord).filter(and_(WebDayRecord.type == type,WebDayRecord.date == date))
    session.close()
    return people_query.all()


def web_get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(WebDayRecord).filter(and_(WebDayRecord.type == type,WebDayRecord.subType == subType,WebDayRecord.date == date))
    session.close()
    return people_query.all()



def web_get_day_record_freq_subtype(date,type,subType,freq):
    session = session_factory()
    people_query = session.query(WebDayRecord).filter(and_(WebDayRecord.type == type,WebDayRecord.subType == subType,WebDayRecord.date == date,WebDayRecord.freq==freq))
    session.close()
    return people_query.all()


def web_get_sell_code_date(date):
    session = session_factory()
    people_query = session.query(WebDayRecord).filter(
        and_(WebDayRecord.date == date, WebDayRecord.type == 'sell'))
    session.close()
    return people_query.all()


def web_delete_stock(code,date):
    session = session_factory()
    session.delete(WebDayRecord)
    session.commit()


if __name__ == "__main__":
    print('1111111111111111')
