from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockUniverse26 import TwoLevelStockUniverse26
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,type,freq,downLineSize,downZSSize,lastDownZS,lastDownZSZG,upLineSize,upZSSize,firstUpZS,firstUpZSZD,closePrice,closeDate,trend,upRise,oneMinuteSignal,fiveMinuteSignal,startPrice,lastZS,isEnterZSLineGG,lastL2LineTrend,checkBuySignal,lastZSSize):
    session = session_factory()
    s1 = TwoLevelStockUniverse26(code=code,date=date,type=type,freq=freq,downLineSize=str(downLineSize),downZSSize=str(downZSSize),lastDownZS=str(lastDownZS),lastDownZSZG=str(lastDownZSZG),upLineSize=str(upLineSize),upZSSize=str(upZSSize),firstUpZS=str(firstUpZS),firstUpZSZD=str(firstUpZSZD),closePrice=str(closePrice),closeDate=str(closeDate),trend=str(trend),upRise=str(upRise),oneMinuteSignal=str(oneMinuteSignal),fiveMinuteSignal=str(fiveMinuteSignal),startPrice=str(startPrice),lastZS=str(lastZS),isEnterZSLineGG=str(isEnterZSLineGG),lastL2LineTrend=str(lastL2LineTrend),checkBuySignal=str(checkBuySignal),lastZSSize=str(lastZSSize))
    session.add(s1)
    session.commit()
    session.close()


# def get_universe_day_stock_list2(date,type):
#     session = session_factory()
#     sql = "SELECT * FROM `twolevelstockuniverse60` WHERE type = "+"'"+type+"' and date='"+date+"'"
#     query_b = text(sql)
#     result = session.execute(query_b)
#     session.close()
#     return result


def get_universe_day_stock_list26(date,type,fiveMinuteSignal):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.type == type,TwoLevelStockUniverse26.fiveMinuteSignal == fiveMinuteSignal))
    session.close()
    return people_query.all()

def get_universe_day_stock_list62(date,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.type == type,TwoLevelStockUniverse26.lastZS != ''))
    session.close()
    return people_query.all()

def get_universe_day_stock_list27(date,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.type == type))
    session.close()
    return people_query.all()
def get_universe_day_stock_list2(date,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.type == type))
    session.close()
    return people_query.all()


def get_universe_day_stock_list2222(date,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.type == type,TwoLevelStockUniverse26.lastZS != ''))
    session.close()
    return people_query.all()

def get_up_zs_zg_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date))
    session.close()
    return people_query.all()



def get_universe_day_stock_list3(date,freq,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.type == type,TwoLevelStockUniverse26.freq == freq))
    session.close()
    return people_query.all()

def get_universe_day_stock_up_zs_zg(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse26).filter(
        and_(TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.fiveMinuteSignal == 'up_zs_zg',TwoLevelStockUniverse26.firstUpZS != '',TwoLevelStockUniverse26.type == 'buy3'))
    session.close()
    return people_query.all()


def remove_universe_stock(code,date,freq,type):
    session = session_factory()
    session.query(TwoLevelStockUniverse26).filter(and_(TwoLevelStockUniverse26.code == code,TwoLevelStockUniverse26.date == date,TwoLevelStockUniverse26.freq == freq,TwoLevelStockUniverse26.type == type)).delete()
    session.commit()




if __name__ == "__main__":
   print('1')
