from datetime import date
from db.common.base import  session_factory
from db.basic.ZSSDayGXRecord import ZSSDayGXRecord
from sqlalchemy import and_,text

def add_zss_gx_stock(code,date,gx):
    session = session_factory()
    s1 = ZSSDayGXRecord(code=code,date=date,gx=gx)
    session.add(s1)
    session.commit()
    session.close()

def get_stock_gx(code,date):
    session = session_factory()
    people_query = session.query(ZSSDayGXRecord).filter(and_(ZSSDayGXRecord.code == code,ZSSDayGXRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_gx_day_list(date):
    session = session_factory()
    people_query = session.query(ZSSDayGXRecord).filter(and_(ZSSDayGXRecord.date == date))
    session.close()
    return people_query.all()

def delete_stock_gx(code,date):
    session = session_factory()
    session.query(ZSSDayGXRecord).filter(and_(ZSSDayGXRecord.code == code,ZSSDayGXRecord.date == date)).delete()
    session.commit()


#1 找出下跌产生1中枢 并且即将产生二中枢 且背驰的股票
def find_being_two_zs_stocks(date):
    session = session_factory()
    sql = "SELECT * FROM zssnumdayrecord WHERE code in (SELECT code FROM zssdayrecord WHERE date='"+date+"' and state in('being_new','being_new2')) and date='"+date+"'  and freq in('60min','30min','15min','5min','1min')"
    print(sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def find_new_two_zs_stocks(date,freq,sub_freq):
    session = session_factory()
    sql = "SELECT * FROM `zssnumdayrecord` WHERE code in (SELECT code FROM zssdayrecord WHERE date='"+date+"' and state='new' and freq='"+sub_freq+"') and date='"+date+"' and new_zs_num>1 and l1_type='buy1' and is_all_down = 1  and l1_freq='"+freq+"' and freq='"+sub_freq+"'"
    print(sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def find_new_one_zs_stocks(date,freq,sub_freq):
    session = session_factory()
    sql = "SELECT * FROM `zssnumdayrecord` WHERE code in (SELECT code FROM zssdayrecord WHERE date='"+date+"' and state='new' and freq='"+sub_freq+"') and date='"+date+"' and new_zs_num>0 and l1_type in('buy2','buy3') and l1_freq='"+freq+"' and freq='"+sub_freq+"'"
    print(sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result





if __name__ == "__main__":
    # print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')
    # pass
    # r = find_being_two_zs_stocks('2023-08-14')
    # print(r)
    print('111')