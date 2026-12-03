from datetime import date
from db.common.base import  *
from db.basic.ZSSNumDayRecord import ZSSNumDayRecord
from sqlalchemy import and_

def add_zss_num__stock(code,date,freq,l1_freq,l1_type,extend_zs_num,new_zs_num,is_all_down,l1_down_rate):
    session = session_factory()
    s1 = ZSSNumDayRecord(code=code,date=date,freq=freq,l1_freq=l1_freq,l1_type=l1_type,extend_zs_num=extend_zs_num,new_zs_num=new_zs_num,is_all_down=is_all_down,l1_down_rate=l1_down_rate)
    session.add(s1)
    session.commit()
    session.close()

def get_stock_zs_num(code,date,l1_freq):
    session = session_factory()
    people_query = session.query(ZSSNumDayRecord).filter(and_(ZSSNumDayRecord.code == code,ZSSNumDayRecord.date == date,ZSSNumDayRecord.l1_freq == l1_freq))
    session.close()
    return people_query.all()

def get_stocks_zs_num_info(date,l1_type,l1_freq,freq):
    session = session_factory()
    people_query = session.query(ZSSNumDayRecord).filter(
        and_(ZSSNumDayRecord.date == date, ZSSNumDayRecord.l1_freq == l1_freq,ZSSNumDayRecord.l1_type == l1_type,ZSSNumDayRecord.freq == freq))
    session.close()
    return people_query.all()

def delete_stock_zs_num(code,date,l1_freq,l1_type,freq):
    session = session_factory()
    session.query(ZSSNumDayRecord).filter(and_(ZSSNumDayRecord.code == code,ZSSNumDayRecord.date == date,ZSSNumDayRecord.l1_freq == l1_freq,ZSSNumDayRecord.freq == freq,ZSSNumDayRecord.l1_type == l1_type)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass