from datetime import date
from db.common.base import  *
from db.basic.MissDayRecord import MissDayRecord
from sqlalchemy import and_

def add_new_miss_date(missDate):
    session = session_factory()
    s1 = MissDayRecord(missDate)
    session.add(s1)
    session.commit()
    session.close()

def get_miss_date():
    session = session_factory()
    people_query = session.query(MissDayRecord)
    session.close()
    return people_query.all()


def remove_miss_date(missDate):
    session = session_factory()
    session.query(MissDayRecord).filter(and_(MissDayRecord.missDate == missDate)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass