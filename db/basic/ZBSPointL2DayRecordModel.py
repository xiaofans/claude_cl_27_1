from datetime import date
from db.common.base import  *
from db.basic.ZBSPointL2DayRecord import ZBSPointL2DayRecord
from sqlalchemy import and_

def add_zbs_point_l2_stock(code,date,buy_type):
    session = session_factory()
    s1 = ZBSPointL2DayRecord(code=code,date=date,buy_type=buy_type)
    session.add(s1)
    session.commit()
    session.close()

def get_zbs_point_l2_stock(code,date):
    session = session_factory()
    people_query = session.query(ZBSPointL2DayRecord).filter(and_(ZBSPointL2DayRecord.code == code,ZBSPointL2DayRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_zbs_point_l2_day_list(date):
    session = session_factory()
    people_query = session.query(ZBSPointL2DayRecord).filter(and_(ZBSPointL2DayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_zbs_l2_point(code,date,buy_type):
    session = session_factory()
    session.query(ZBSPointL2DayRecord).filter(and_(ZBSPointL2DayRecord.code == code,
                                                 ZBSPointL2DayRecord.date == date,
                                                 ZBSPointL2DayRecord.buy_type == buy_type)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass