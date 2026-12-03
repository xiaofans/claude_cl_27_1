from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockUniverse25 import TwoLevelStockUniverse25
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,type,freq,l1Rise,l1GrowLineSize,l1GrowZSSize,l1UpForce,l2Signal,l2GrowType,l2GrowLineSize,l2GrowZSSize,macdNearZero,l2BCRate,l2MacdSignal,l2LastMacd,l0_trend,l0_trend_first_3buy,l1_last_zs_size,l1DifCrossZeroTimes,l1DifCrossZeroLastTime,checkBuySignal,l1MacdGoldDifAboveZeroTimes,l1MacdGoldDifAboveZeroLastTime,
                               lineMacdArea,bcLines,trendLineMacdArea,trendBcLines,upNotbcLines,upLineMacdArea,upNotbcLinesSize,l2LastLineTrend,l2LastUpLineStartPrice,l2LastLineFinished,l2UpGrowLineSize,l2UpGrowZSSize,l2TwoZSDown,l2TwoZSUp):
    session = session_factory()
    s1 = TwoLevelStockUniverse25(code=code,date=date,type=type,freq=freq,l1Rise=l1Rise,l1GrowLineSize=l1GrowLineSize,l1GrowZSSize=l1GrowZSSize,l1UpForce=l1UpForce,l2Signal=l2Signal,l2GrowType=l2GrowType,
                                 l2GrowLineSize=l2GrowLineSize,l2GrowZSSize=l2GrowZSSize,macdNearZero=macdNearZero,l2BCRate=l2BCRate,l2MacdSignal=l2MacdSignal,l2LastMacd=l2LastMacd,
                                 l0Trend=l0_trend,l0First3Buy=l0_trend_first_3buy,l1LastZSSize=l1_last_zs_size,l1DifCrossZeroTimes=str(l1DifCrossZeroTimes),l1DifCrossZeroLastTime=str(l1DifCrossZeroLastTime),checkBuySignal=str(checkBuySignal),
                                 l1MacdGoldDifAboveZeroTimes=str(l1MacdGoldDifAboveZeroTimes),l1MacdGoldDifAboveZeroLastTime=str(l1MacdGoldDifAboveZeroLastTime),lineMacdArea=str(lineMacdArea),bcLines=str(bcLines),trendLineMacdArea=str(trendLineMacdArea),
                                 trendBcLines=str(trendBcLines),upNotbcLines=str(upNotbcLines),upLineMacdArea=str(upLineMacdArea),upNotbcLinesSize=str(upNotbcLinesSize),l2LastLineTrend=str(l2LastLineTrend),l2LastUpLineStartPrice=str(l2LastUpLineStartPrice),l2LastLineFinished=str(l2LastLineFinished),l2UpGrowLineSize=str(l2UpGrowLineSize),l2UpGrowZSSize=str(l2UpGrowZSSize),l2TwoZSDown=str(l2TwoZSDown),l2TwoZSUp=str(l2TwoZSUp))
    session.add(s1)
    session.commit()
    session.close()


def get_universe_day_stock_list2(date):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse25).filter(
        and_(TwoLevelStockUniverse25.date == date))
    session.close()
    return people_query.all()

def get_universe_day_stock_list2c1(date):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniverse49` WHERE  type in('buy2','buy1')  and l2TwoZSUp = '1' and date = '"+date + "'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_universe_day_stock_list2c2(date):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniverse49` WHERE  type in('buy3')  and l2TwoZSDown = '1' and date = '" + date + "'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_universe_day_stock_list2buy3(date):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniverse49` WHERE  type in('buy3')   and date = '" + date + "'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_universe_day_stock_checkbuy(date,type):
    session = session_factory()
    sql = "SELECT * FROM `twolevelstockuniverse56` WHERE checkBuySignal = "+"'"+type+"' and date='"+date+"'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_universe_day_stock_list22(date,l2GrowLineSize):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse25).filter(
        and_(TwoLevelStockUniverse25.date == date,TwoLevelStockUniverse25.l2GrowLineSize >= l2GrowLineSize))
    session.close()
    return people_query.all()

def get_universe_day_stock_list3(date,freq,type):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverse25).filter(
        and_(TwoLevelStockUniverse25.date == date,TwoLevelStockUniverse25.type == type,TwoLevelStockUniverse25.freq == freq))
    session.close()
    return people_query.all()




def remove_universe_stock(code,date,freq,type):
    session = session_factory()
    session.query(TwoLevelStockUniverse25).filter(and_(TwoLevelStockUniverse25.code == code,TwoLevelStockUniverse25.date == date,TwoLevelStockUniverse25.freq == freq,TwoLevelStockUniverse25.type == type)).delete()
    session.commit()




if __name__ == "__main__":
   print('1')
