from datetime import date
from db.common.base import  *
from db.basic.DailyOperateLog import DailyOperateLog
from sqlalchemy import and_
def create_day_record(date,log):
    session = session_factory()
    s1 = DailyOperateLog(date=date,log=log)
    session.add(s1)
    session.commit()
    session.close()


def get_day_record(date):
    session = session_factory()
    people_query = session.query(DailyOperateLog).filter(DailyOperateLog.date == date)
    session.close()
    return people_query.all()



def delete_date_log_record(date):
    session = session_factory()
    session.query(DailyOperateLog).filter(and_(DailyOperateLog.date == date)).delete()
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031',10,2)
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(s)