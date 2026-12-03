from datetime import date
from db.common.base import  *
from db.basic.TSBuySellRecord import TSBuySellRecord
from sqlalchemy import and_
def create_day_record(code,date,type,subType,sPrice):
    session = session_factory()
    s1 = TSBuySellRecord(code=code,date=date,type=type,subType= subType,sPrice=sPrice,remark='')
    session.add(s1)
    session.commit()
    session.close()


def get_day_record(date):
    session = session_factory()
    people_query = session.query(TSBuySellRecord).filter(TSBuySellRecord.date == date)
    session.close()
    return people_query.all()

def get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(TSBuySellRecord).filter(and_(TSBuySellRecord.type == type,TSBuySellRecord.subType == subType,TSBuySellRecord.date == date))
    session.close()
    return people_query.all()

def get_stock_s_price(code,date):
    session = session_factory()
    people_query = session.query(TSBuySellRecord).filter(and_(TSBuySellRecord.code == code,TSBuySellRecord.date == date))
    session.close()
    stock_list =  people_query.all()
    priceArr = []
    for s in stock_list:
        priceArr.append(s.sPrice)
    return priceArr


def get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(TSBuySellRecord).filter(and_(TSBuySellRecord.type == type,TSBuySellRecord.subType == subType,TSBuySellRecord.date == date))
    session.close()
    return people_query.all()


def get_stock_record_info(code):
    session = session_factory()
    people_query = session.query(TSBuySellRecord).filter(and_(TSBuySellRecord.code == code))
    session.close()
    return people_query.all()

def get_stock_record_date_info(code,date):
    session = session_factory()
    people_query = session.query(TSBuySellRecord).filter(and_(TSBuySellRecord.code == code,TSBuySellRecord.date == date,TSBuySellRecord.type == 'buy'))
    session.close()
    return people_query.all()


def delete_stock(code,date):
    session = session_factory()
    session.delete(TSBuySellRecord)
    session.commit()


if __name__ == "__main__":
    #prices = get_stock_s_price('002165.sz','2021-10-28')
    #print(prices)
    stocks = get_stock_record_date_info('002165.sz','2021-11-12')
    print(stocks)