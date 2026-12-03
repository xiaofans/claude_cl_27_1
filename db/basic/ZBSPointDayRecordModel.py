from datetime import date
from db.common.base import  *
from db.basic.ZBSPointDayRecord import ZBSPointDayRecord
from sqlalchemy import and_

def add_zbs_point_stock(code,date,l1_freq,l2_freq,l1_type,l2_type,near_zero_days_count):
    session = session_factory()
    s1 = ZBSPointDayRecord(code=code,date=date,l1_freq=l1_freq,l2_freq=l2_freq,l1_type=l1_type,l2_type=l2_type,near_zero_days_count=near_zero_days_count)
    session.add(s1)
    session.commit()
    session.close()

def get_zbs_point_stock(code,date):
    session = session_factory()
    people_query = session.query(ZBSPointDayRecord).filter(and_(ZBSPointDayRecord.code == code,ZBSPointDayRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_zbs_point_day_list(date):
    session = session_factory()
    people_query = session.query(ZBSPointDayRecord).filter(and_(ZBSPointDayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_zbs_point(code,date,l1_freq,l2_freq,l1_type,l2_type):
    session = session_factory()
    session.query(ZBSPointDayRecord).filter(and_(ZBSPointDayRecord.code == code,
                                                 ZBSPointDayRecord.date == date,
                                                 ZBSPointDayRecord.l1_freq == l1_freq,
                                                 ZBSPointDayRecord.l2_freq == l2_freq,
                                                 ZBSPointDayRecord.l1_type == l1_type,
                                                 ZBSPointDayRecord.l2_type == l2_type)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass