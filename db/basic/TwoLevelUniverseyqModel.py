from datetime import date
from db.common.base import  *
from db.basic.TwoLevelStockUniverseyq import TwoLevelStockUniverseyq
from sqlalchemy import and_,text,Integer
from sqlalchemy.sql.expression import func

def create_stock_universe_item(code,date,filterMode,supportPrice,tradeTime,tradePrice,l1freq,l2freq,l2signal,l3freq,l1type,l2GrowLineSize,l2GrowZSSize,l3signal,l4signal,l2areasignal,breakLines,growLines,macdNearZeroType,downRate,macdNearoZeroType2,ismacdNearZero,znum):
    session = session_factory()
    s1 = TwoLevelStockUniverseyq(code=code,date=date,filterMode=filterMode,supportPrice=supportPrice,tradeTime=tradeTime,tradePrice=tradePrice,l1freq=l1freq,l2freq=l2freq,l2signal=l2signal,l3freq=l3freq,l1type=l1type,l2GrowLineSize=l2GrowLineSize,l2GrowZSSize=l2GrowZSSize,l3signal=l3signal,l4signal=l4signal,l2areasignal=l2areasignal,breakLines=breakLines,growLines=growLines,macdNearZeroType=macdNearZeroType,downRate=downRate,macdNearoZeroType2=macdNearoZeroType2,ismacdNearZero=ismacdNearZero,znum=znum)
    session.add(s1)
    session.commit()
    session.close()




def get_universe_day_stock_list(date,filterMode,l1freq):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverseyq).filter(
        and_(TwoLevelStockUniverseyq.filterMode == filterMode,TwoLevelStockUniverseyq.l1freq == l1freq,TwoLevelStockUniverseyq.date == date))
    session.close()
    return people_query.all()


def get_universe_day_stock_info(code):
    session = session_factory()
    people_query = session.query(TwoLevelStockUniverseyq).filter(
        and_(TwoLevelStockUniverseyq.code == code))
    session.close()
    return people_query.all()


def remove_universe_stock2(code,date,l1freq,l2freq,l3freq):
    session = session_factory()
    session.query(TwoLevelStockUniverseyq).filter(and_(TwoLevelStockUniverseyq.code == code,
                                                      TwoLevelStockUniverseyq.date == date,
                                                      TwoLevelStockUniverseyq.l1freq == l1freq,
                                                      TwoLevelStockUniverseyq.l2freq == l2freq,
                                                      TwoLevelStockUniverseyq.l3freq == l3freq,
                                                      )).delete()
    session.commit()


if __name__ == "__main__":
   print('1')
