from datetime import date
from db.common.base import  *
from db.basic.DailySellStockInfo import DailySellStockInfo
from sqlalchemy import and_

def add_new_daily_sell_stock(code,calDate,shouldSell):
    session = session_factory()
    s1 = DailySellStockInfo(code=code,calDate=calDate,shouldSell=shouldSell)
    session.add(s1)
    session.commit()
    session.close()

def get_daily_sell_stock(calDate):
    session = session_factory()
    people_query = session.query(DailySellStockInfo).filter(and_(DailySellStockInfo.calDate == calDate))
    session.close()
    return people_query.all()


def remove_hold_stock(code):
    session = session_factory()
    session.query(DailySellStockInfo).filter(and_(DailySellStockInfo.code == code)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    add_new_hold_stock('002096.sz','s3','2022-01-05')