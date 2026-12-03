from datetime import date
from db.common.base import  *
from db.basic.MyHoldStockInfo import MyHoldStockInfo
from sqlalchemy import and_

def add_new_hold_stock(code,type,buyDate):
    session = session_factory()
    s1 = MyHoldStockInfo(code=code,type=type,buyDate=buyDate)
    session.add(s1)
    session.commit()
    session.close()

def get_hold_stock():
    session = session_factory()
    people_query = session.query(MyHoldStockInfo)
    session.close()
    return people_query.all()

def get_hold_stock_type(code):
    session = session_factory()
    people_query = session.query(MyHoldStockInfo).filter(and_(MyHoldStockInfo.code == code))
    session.close()
    return people_query.all()


def remove_hold_stock(code):
    session = session_factory()
    session.query(MyHoldStockInfo).filter(and_(MyHoldStockInfo.code == code)).delete()
    session.commit()


if __name__ == "__main__":
    # print('11111')
    add_new_hold_stock('002096.sz','s3','2022-01-05')