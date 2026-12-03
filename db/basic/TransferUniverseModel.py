from datetime import date
from db.common.base import  *
from db.basic.TransferUniverse import TransferUniverse
from sqlalchemy import and_,text

def create_filter_kind_stock(code,date,filter_kind_date,freq,type,kind,info):
    session = session_factory()
    s1 = TransferUniverse(code=code,date=date,filter_kind_date=filter_kind_date,freq=freq,type=type,kind=kind,info=info)
    session.add(s1)
    session.commit()
    session.close()


def get_filter_lind_list(date,kind,freq,type):
    session = session_factory()
    people_query = session.query(TransferUniverse).filter(
        and_(TransferUniverse.filter_kind_date == date,TransferUniverse.freq == freq,TransferUniverse.kind == kind,TransferUniverse.type == type))
    session.close()
    print('get_filter_lind_list')
    return people_query.all()

def get_filter_kind_list44(date,freq,kind):
    session = session_factory()
    people_query = session.query(TransferUniverse).filter(
        and_(TransferUniverse.filter_kind_date == date,TransferUniverse.freq == freq,TransferUniverse.kind == kind))
    session.close()
    return people_query.all()

def get_filter_kind_list11(date,freq,type):
    session = session_factory()
    people_query = session.query(TransferUniverse).filter(
        and_(TransferUniverse.filter_kind_date == date,TransferUniverse.freq == freq,TransferUniverse.type == type))
    session.close()
    return people_query.all()

def get_filter_lind_list2(date,kind):
    session = session_factory()
    people_query = session.query(TransferUniverse).filter(
        and_(TransferUniverse.filter_kind_date == date,TransferUniverse.kind == kind))
    session.close()
    return people_query.all()

def get_filter_lind_list3(date):
    session = session_factory()
    people_query = session.query(TransferUniverse).filter(
        and_(TransferUniverse.filter_kind_date == date))
    session.close()
    return people_query.all()

def get_filter_stock_info_list(date,code,freq,type):
    session = session_factory()
    sql = "SELECT * FROM transferuniverse25 WHERE code = '"+code+"' and type='"+type+"' and freq='"+freq+"' and filter_kind_date='"+date+"' and kind='not_grow' ORDER BY date ASC"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


if __name__ == "__main__":
   print('1')
