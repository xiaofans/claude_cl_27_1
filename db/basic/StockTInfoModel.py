from datetime import date
from db.common.base import  *
from db.basic.StockTInfo import StockTInfo
from sqlalchemy import and_

def add_new_stock_t(code,tBeforeAmount,tStartDate,tSellPrice,tBuyPrice,tState):
    session = session_factory()
    s1 = StockTInfo(code=code,tBeforeAmount=tBeforeAmount,tStartDate=tStartDate,tSellPrice=tSellPrice,tBuyPrice=tBuyPrice,tState=tState)
    session.add(s1)
    session.commit()
    session.close()

def get_stock_t():
    session = session_factory()
    people_query = session.query(StockTInfo)
    session.close()
    return people_query.all()

# def get_hold_stock_type(code):
#     session = session_factory()
#     people_query = session.query(MyHoldStockInfo).filter(and_(MyHoldStockInfo.code == code))
#     session.close()
#     return people_query.all()


def remove_hold_stock_t(code):
    session = session_factory()
    session.query(StockTInfo).filter(and_(StockTInfo.code == code)).delete()
    session.commit()


if __name__ == "__main__":
    print('11111')
