from datetime import date
from db.common.base import  *
from db.basic.ZSSDayRecord import ZSSDayRecord
from sqlalchemy import and_

def add_zss_stock(code,date,freq,state,zd,dd,zg,gg):
    session = session_factory()
    s1 = ZSSDayRecord(code=code,date=date,freq=freq,state=state,zd=zd,dd=dd,zg=zg,gg=gg)
    session.add(s1)
    session.commit()
    session.close()

def get_stock_zs(code,date):
    session = session_factory()
    people_query = session.query(ZSSDayRecord).filter(and_(ZSSDayRecord.code == code,ZSSDayRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_zs_day_list(date):
    session = session_factory()
    people_query = session.query(ZSSDayRecord).filter(and_(ZSSDayRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_zs(code,date,freq):
    session = session_factory()
    session.query(ZSSDayRecord).filter(and_(ZSSDayRecord.code == code,ZSSDayRecord.date == date,ZSSDayRecord.freq == freq)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    pass