from datetime import date
from db.common.base import  *
from db.basic.ClassifySignalDayStockInfo import ClassifySignalDayStockInfo
from sqlalchemy import and_,text

def create_signal_day_stock_kind_info(code,date,freq,kind):
    session = session_factory()
    s1 = ClassifySignalDayStockInfo(code=code,date=date,freq=freq,kind=kind)
    session.add(s1)
    session.commit()
    session.close()


def get_signal_day_stock_kind_list(date,freq,kind):
    session = session_factory()
    people_query = session.query(ClassifySignalDayStockInfo).filter(
        and_(ClassifySignalDayStockInfo.date == date,ClassifySignalDayStockInfo.freq == freq,ClassifySignalDayStockInfo.kind == kind))
    session.close()
    return people_query.all()



def get_signal_day_stock_kind_info(code,freq,date):
    session = session_factory()
    people_query = session.query(ClassifySignalDayStockInfo).filter(
        and_(ClassifySignalDayStockInfo.code == code,ClassifySignalDayStockInfo.date == date,ClassifySignalDayStockInfo.freq == freq))
    session.close()
    return people_query.all()


if __name__ == "__main__":
   print('1')
