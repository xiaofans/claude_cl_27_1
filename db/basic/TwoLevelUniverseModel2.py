from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockUniverse2 import TwoLevelStockUniverse2
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,l1date,l1freq,l2freq,l1type,l3freq,growInfo,growType,clsignal2,growSize,clsignal,clsignal3,downRate,l3zsFinished,macdNearZero,macdNearZero2,growLineSize,l3zsTrend,l2signal,l1signal,macdGoldCross):
    session = session_factory()
    s1 = TwoLevelStockUniverse2(code=code,date=date,l1date=l1date,l1freq=l1freq,l2freq=l2freq,l1type=l1type,l3freq=l3freq,growInfo=growInfo,growType=growType,clsignal2=clsignal2,growSize=growSize,clsignal=clsignal,clsignal3=clsignal3,downRate=downRate,l3zsFinished=l3zsFinished,macdNearZero=macdNearZero,macdNearZero2=str(macdNearZero2),growLineSize=growLineSize,l3zsTrend=l3zsTrend,l2signal=l2signal,l1signal=l1signal,macdGoldCross=macdGoldCross)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list(date,clsignal,growType):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.clsignal == clsignal,TwoLevelStockUniverse2.growType == growType))
    session.close()
    return people_query.all()




def get_universe_day_stock_list_type_zs(date,growType,l2signal,l1freq):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.growType == growType,TwoLevelStockUniverse2.l2signal == l2signal,TwoLevelStockUniverse2.l1freq == l1freq))
    session.close()
    return people_query.all()

def get_universe_day_stock_list_type_zs_line(date,growType,l2signal,l1freq):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.growType == growType,TwoLevelStockUniverse2.l2signal == l2signal,TwoLevelStockUniverse2.l1freq == l1freq,TwoLevelStockUniverse2.growLineSize > 2))
    session.close()
    return people_query.all()

def get_universe_day_stock_list_type_line(date,growType,l2signal,l1freq):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.growType == growType,TwoLevelStockUniverse2.l2signal == l2signal,TwoLevelStockUniverse2.l1freq == l1freq,TwoLevelStockUniverse2.growLineSize > 2))
    session.close()
    return people_query.all()


def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date))
    session.close()
    return people_query.all()

def get_universe_day_stock_list33(date,freql1,typel1):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.l1freq == freql1,TwoLevelStockUniverse2.l1type == typel1))
    session.close()
    return people_query.all()

def get_universe_day_stock_list3(date,code,freql2):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.code == code,TwoLevelStockUniverse2.l2freq == freql2))
    session.close()
    return people_query.all()

def get_universe_day_stock_info(date,code):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse2).filter(
        and_(TwoLevelStockUniverse2.date == date,TwoLevelStockUniverse2.code == code))
    session.close()
    return people_query.all()

def get_universe_day_stock_list5(date,l1freq):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniversetyq26` WHERE clsignal != '' and macdNearZero2 = 'True' and l1freq='"+l1freq+"'  and date='" + date + "'"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

# SELECT * FROM `twolevelstockuniversetyq21` WHERE date='2024-01-15' and l1freq = '60min' and growType = 'line' and l1type = 'buy3' and l2signal = 'seg_buy' and growLineSize = '3';

# SELECT * FROM `twolevelstockuniversetyq21` WHERE date='2024-01-15'  and l1freq = '60min' and growType = 'zs' and l1type = 'buy3' and l2signal = 'buy1';

# SELECT * FROM `twolevelstockuniversetyq21` WHERE date='2024-01-15'  and l1freq = '60min' and growType = 'zs_line' and l1type = 'buy3' and l2signal = 'seg_buy';




def get_day_all_hx_list(date):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniversetyq26` WHERE clsignal != '' and macdNearZero2 = 'True' and (clsignal2 like '%buy3%' or clsignal2 like '%buy3%') and growType = 'zs'  and date='"+date+"'"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_day_grow_line_list(date,l1freq,l1type):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniversetyq24` WHERE date='"+date+"' and l1freq = '"+l1freq+"' and growType = 'line' and l1type = '"+l1type+"' and l2signal = 'seg_buy' and growLineSize >= 3"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_day_grow_zs_list(date,l1freq,l1type):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniversetyq24` WHERE date='"+date+"' and l1freq = '"+l1freq+"' and growType = 'zs' and l1type = '"+l1type+"' and l2signal = 'buy1'"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_day_grow_zs_line_list(date,l1freq,l1type):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniversetyq24` WHERE date='"+date+"' and l1freq = '"+l1freq+"' and growType = 'zs_line' and l1type = '"+l1type+"' and l2signal = 'seg_buy' and growLineSize >= 3"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_trade_day_stocks(date):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniversetyq26` WHERE growType = 'zs' and clsignal in('zs_leave_up_buy','zs_leave_up_growing_buy') and macdNearZero2 = 'True' and (clsignal2 like '%buy3%' or clsignal3 like '%buy3%') and date='"+date+"'"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def remove_universe_stock(code,date):
    session = session_factory()
    session.query(TwoLevelStockUniverse2).filter(and_(TwoLevelStockUniverse2.code == code,TwoLevelStockUniverse2.date == date)).delete()
    session.commit()

def remove_universe_stock2(code,date,l1freq,l2freq,l3freq,l1type,growType):
    session = session_factory()
    session.query(TwoLevelStockUniverse2).filter(and_(TwoLevelStockUniverse2.code == code,
                                                      TwoLevelStockUniverse2.date == date,
                                                      TwoLevelStockUniverse2.l1freq == l1freq,
                                                      TwoLevelStockUniverse2.l2freq == l2freq,
                                                      TwoLevelStockUniverse2.l3freq == l3freq,
                                                      TwoLevelStockUniverse2.l1type == l1type,
                                                      TwoLevelStockUniverse2.growType == growType
                                                      )).delete()
    session.commit()


if __name__ == "__main__":
   print('1')
