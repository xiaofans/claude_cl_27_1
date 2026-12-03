from datetime import date
from db.common.base import  *
from db.basic.ZBSPointL3DayRecord import ZBSPointL3DayRecord
from sqlalchemy import and_

def add_zbs_point_l3_stock(code,date,trade_type,freq,trade_time,last_line,pre_line,trade_price,trade_line_area1,trade_line_area2,trade_bc_percent,support_price):
    session = session_factory()
    s1 = ZBSPointL3DayRecord(code=code,date=date,trade_type=trade_type,freq=freq,trade_time=trade_time,last_line=last_line,pre_line=pre_line,
                             trade_price=trade_price,trade_line_area1=trade_line_area1,trade_line_area2=trade_line_area2,trade_bc_percent=trade_bc_percent,support_price=support_price)
    session.add(s1)
    session.commit()
    session.close()

def get_zbs_point_l3_stock(code,date):
    session = session_factory()
    people_query = session.query(ZBSPointL3DayRecord).filter(and_(ZBSPointL3DayRecord.code == code,ZBSPointL3DayRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_zbs_point_l3_day_list(date):
    session = session_factory()
    people_query = session.query(ZBSPointL3DayRecord).filter(and_(ZBSPointL3DayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_zbs_l3_point(code,date,buy_type,freq):
    session = session_factory()
    session.query(ZBSPointL3DayRecord).filter(and_(ZBSPointL3DayRecord.code == code,
                                                 ZBSPointL3DayRecord.date == date,
                                                 ZBSPointL3DayRecord.trade_type == buy_type,
                                                ZBSPointL3DayRecord.freq == freq)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass