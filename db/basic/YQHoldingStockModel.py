from datetime import date
from db.common.base import  *
from db.basic.YQHoldingStock import YQHoldingStock
from sqlalchemy import and_
def create_holding_record(code,buyDate,supportPrice,type,signal,signalMark):
    session = session_factory()
    s1 = YQHoldingStock(code=code,buyDate=buyDate,supportPrice=supportPrice,type=type,signal=signal,signalMark=signalMark)
    session.add(s1)
    session.commit()
    session.close()

def get_holding_stock_record_info(code):
    session = session_factory()
    people_query = session.query(YQHoldingStock).filter(and_(YQHoldingStock.code == code))
    session.close()
    return people_query.all()


def delete_holding_stock_record(code):
    session = session_factory()
    session.query(YQHoldingStock).filter(and_(YQHoldingStock.code == code)).delete()
    session.commit()

def delete_holding_stock():
    session = session_factory()
    session.query(YQHoldingStock).delete()
    session.commit()


if __name__ == "__main__":
  pass
