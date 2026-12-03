from datetime import date
from db.common.base import  *
from db.basic.YQDailyTradeStockInfo import YQDailyTradeStockInfo
from sqlalchemy import and_

def add_new_daily_trade_stock(code,tradeDate,tradeType,tradeTime,tradeId):
    session = session_factory()
    s1 = YQDailyTradeStockInfo(code=code,tradeDate=tradeDate,tradeType=tradeType,tradeTime=tradeTime,tradeId=tradeId)
    session.add(s1)
    session.commit()
    session.close()

def get_daily_trade_stock(tradeDate):
    session = session_factory()
    people_query = session.query(YQDailyTradeStockInfo).filter(and_(YQDailyTradeStockInfo.tradeDate == tradeDate))
    session.close()
    return people_query.all()


def remove_trade_stock(code):
    session = session_factory()
    session.query(YQDailyTradeStockInfo).filter(and_(YQDailyTradeStockInfo.code == code)).delete()
    session.commit()


if __name__ == "__main__":
    print('11111')
    # add_new_hold_stock('002096.sz','s3','2022-01-05')