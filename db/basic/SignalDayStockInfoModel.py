from datetime import date
from db.common.base import  *
from db.basic.SignalDayStockInfo import SignalDayStockInfo
from sqlalchemy import and_,text

def create_signal_day_stock_info(code,date,freq,score,line_start,line_end,force_rate,type):
    session = session_factory()
    s1 = SignalDayStockInfo(code=code,date=date,freq=freq,score=score,line_start=line_start,line_end=line_end,force_rate=force_rate,type=type)
    session.add(s1)
    session.commit()
    session.close()


def get_signal_day_stock_list(date,freq,type):
    session = session_factory()
    people_query = session.query(SignalDayStockInfo).filter(
        and_(SignalDayStockInfo.date == date,SignalDayStockInfo.freq == freq,SignalDayStockInfo.type == type))
    session.close()
    return people_query.all()

def get_signal_day_stock_list2(date,type):
    session = session_factory()
    sql = "SELECT * FROM `signaldaystockinfo3` WHERE type='"+type+"' and freq in ('5min','15min')  and date='" + date + "'"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_signal_day_stock_info(code,freq,date):
    session = session_factory()
    people_query = session.query(SignalDayStockInfo).filter(
        and_(SignalDayStockInfo.code == code,SignalDayStockInfo.date == date,SignalDayStockInfo.freq == freq))
    session.close()
    return people_query.all()


if __name__ == "__main__":
   print('1')
