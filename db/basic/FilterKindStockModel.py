from datetime import date
from db.common.base import  *
from db.basic.FilterKindStock import FilterKindStock
from sqlalchemy import and_,text

def create_filter_kind_stock(code,date,filter_kind_date,freq,type,kind,info):
    session = session_factory()
    s1 = FilterKindStock(code=code,date=date,filter_kind_date=filter_kind_date,freq=freq,type=type,kind=kind,info=info)
    session.add(s1)
    session.commit()
    session.close()


def get_filter_lind_list(date,kind,freq,type):
    session = session_factory()
    people_query = session.query(FilterKindStock).filter(
        and_(FilterKindStock.filter_kind_date == date,FilterKindStock.freq == freq,FilterKindStock.kind == kind,FilterKindStock.type == type))
    session.close()
    return people_query.all()

def get_filter_kind_list44(date,freq,kind):
    session = session_factory()
    people_query = session.query(FilterKindStock).filter(
        and_(FilterKindStock.filter_kind_date == date,FilterKindStock.freq == freq,FilterKindStock.kind == kind))
    session.close()
    return people_query.all()

def get_filter_kind_list11(date,freq,type):
    session = session_factory()
    people_query = session.query(FilterKindStock).filter(
        and_(FilterKindStock.filter_kind_date == date,FilterKindStock.freq == freq,FilterKindStock.type == type))
    session.close()
    return people_query.all()

def get_filter_lind_list2(date,kind):
    session = session_factory()
    people_query = session.query(FilterKindStock).filter(
        and_(FilterKindStock.filter_kind_date == date,FilterKindStock.kind == kind))
    session.close()
    return people_query.all()

def get_filter_stock_info_list(date,code,freq,type):
    session = session_factory()
    sql = "SELECT * FROM filterkindstock WHERE code = '"+code+"' and type='"+type+"' and freq='"+freq+"' and filter_kind_date='"+date+"' and kind='not_grow' ORDER BY date ASC"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_filter_stock_two_level_list(date,freq1,type1,freq2,type2):
    session = session_factory()
    sql = "select * from (SELECT * FROM `filterkindstock` WHERE filter_kind_date = '"+date+"' and freq='"+freq1+"' and type='"+type1+"' and kind='not_grow') as a,(SELECT * FROM `filterkindstock` WHERE filter_kind_date = '"+date+"' and freq='"+freq2+"' and type='"+type2+"' and kind = 'not_grow') as b WHERE a.code = b.code "
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_filter_stock_two_level_list2(date):
    session = session_factory()
    sql = "select * from (SELECT * FROM `filterkindstock` WHERE filter_kind_date = '"+date+"' and kind='not_grow' and freq = '60min' and type in('buy3','buy2')) as a,(SELECT * FROM `dayrecord2` WHERE date = '"+date+"' and type='buy'  and subType in('buy1') and freq='5min') as b WHERE a.code = b.code and a.date != b.date;"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result
def get_filter_stock_two_level_list3(date,freq1,freq2,type1,type2):
    session = session_factory()
    sql = "select * from (SELECT * FROM `filterkindstock` WHERE filter_kind_date = '"+date+"' and kind='not_grow' and freq = '"+freq1+"' and type ='"+type1+"') as a,(SELECT * FROM `dayrecord2` WHERE date = '"+date+"' and type='buy'  and subType ='"+type2+"' and freq='"+freq2+"') as b WHERE a.code = b.code and a.date != b.date;"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

if __name__ == "__main__":
   print('1')
