from datetime import date
from db.common.base import  *
from db.basic.ZBSPointL3PriceDayRecord import ZBSPointL3PriceDayRecord
from sqlalchemy import and_

def add_zbs_point_l3_price_stock(code,date,support_price,target_price,is_zs_finished):
    session = session_factory()
    s1 = ZBSPointL3PriceDayRecord(code=code,date=date,support_price=support_price,target_price=target_price,is_zs_finished=is_zs_finished)
    session.add(s1)
    session.commit()
    session.close()

def get_zbs_point_l3_price_stock(code,date):
    session = session_factory()
    people_query = session.query(ZBSPointL3PriceDayRecord).filter(and_(ZBSPointL3PriceDayRecord.code == code,ZBSPointL3PriceDayRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_zbs_point_l3_price_day_list(date):
    session = session_factory()
    people_query = session.query(ZBSPointL3PriceDayRecord).filter(and_(ZBSPointL3PriceDayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_zbs_l3_price(code,date):
    session = session_factory()
    session.query(ZBSPointL3PriceDayRecord).filter(and_(ZBSPointL3PriceDayRecord.code == code,
                                                 ZBSPointL3PriceDayRecord.date == date)).delete()
    session.commit()



if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass