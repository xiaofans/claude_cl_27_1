from datetime import date
from db.common.base import  *
from db.basic.TradeSignalDayRecord import TradeSignalDayRecord
from sqlalchemy import and_,text
def create_trade_signal_day_record(code,date,tradeTime,supportPrice,buyFreq,isReal):
    session = session_factory()
    s1 = TradeSignalDayRecord(code=code,date=date,tradeTime=tradeTime,supportPrice=supportPrice,buyFreq=buyFreq,isReal=str(isReal))
    session.add(s1)
    session.commit()
    session.close()


def get_trade_signal_day_record(date):
    session = session_factory()
    people_query = session.query(TradeSignalDayRecord).filter(TradeSignalDayRecord.date == date)
    session.close()
    return people_query.all()

def get_trade_signal_stock_record(date,code):
    session = session_factory()
    people_query = session.query(TradeSignalDayRecord).filter(TradeSignalDayRecord.date == date,TradeSignalDayRecord.code == code)
    session.close()
    return people_query.all()

def get_trade_signal_stock_record2(code):
    session = session_factory()
    people_query = session.query(TradeSignalDayRecord).filter(TradeSignalDayRecord.code == code)
    session.close()
    return people_query.all()


def remove_trade_signal_stock(code,date,buyFreq,isReal):
    session = session_factory()
    session.query(TradeSignalDayRecord).filter(and_(TradeSignalDayRecord.code == code,
                                                    TradeSignalDayRecord.date == date,
                                                    TradeSignalDayRecord.buyFreq == buyFreq,
                                                    TradeSignalDayRecord.isReal == isReal)).delete()
    session.commit()

if __name__ == "__main__":
    print('1')
