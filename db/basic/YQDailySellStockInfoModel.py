from datetime import date
from db.common.base import  *
from db.basic.YQDailySellStockInfo import YQDailySellStockInfo
from sqlalchemy import and_

def add_new_daily_sell_stock(code,tradeDate,freq,sellType,sellTime,sellReason,sellLine):
    session = session_factory()
    s1 = YQDailySellStockInfo(code=code,tradeDate=tradeDate,sellType=sellType,sellReason=sellReason,sellLine=sellLine,sellTime=sellTime,freq=freq)
    session.add(s1)
    session.commit()
    session.close()

def get_daily_sell_stock(tradeDate):
    session = session_factory()
    people_query = session.query(YQDailySellStockInfo).filter(and_(YQDailySellStockInfo.tradeDate == tradeDate))
    session.close()
    return people_query.all()


def remove_stock(code):
    session = session_factory()
    session.query(YQDailySellStockInfo).filter(and_(YQDailySellStockInfo.code == code)).delete()
    session.commit()


if __name__ == "__main__":
    print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')