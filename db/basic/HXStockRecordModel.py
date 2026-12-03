from datetime import date
from db.common.base import  *
from db.basic.HXStockRecord import HXStockRecord
from sqlalchemy import and_,text
def create_hx_stock_record(code,date,rise,subType):
    session = session_factory()
    s1 = HXStockRecord(code=code,date=date,rise=rise,subType=subType)
    session.add(s1)
    session.commit()
    session.close()

def get_hx_stock_list(date):
    session = session_factory()
    people_query = session.query(HXStockRecord).filter(and_(HXStockRecord.date == date))
    session.close()
    return people_query.all()


def delete_hx_stock_date(date):
    session = session_factory()
    session.delete(HXStockRecord).filter(and_(HXStockRecord.date == date))
    session.commit()

def get_recent_hx_stock_list(date,sql_part):
    session = session_factory()
    sql = "select b.code,count(b.code) as countsum from (SELECT * FROM `dayrecord2` WHERE date='"+date+"' and subType='buy3') as a , (select * from hxstockrecord WHERE date in("+sql_part+") ) as b WHERE a.code=b.code  ORDER BY countsum"
    #sql = "select * from dayrecord2 WHERE date in("+sql_part+")"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_recent_hx_stock_macd_list(sql_part):
    session = session_factory()
    sql = "select * from hxstockrecord WHERE date in("+sql_part+")"
    #sql = "select * from dayrecord2 WHERE date in("+sql_part+")"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

if __name__ == "__main__":
    print('')
