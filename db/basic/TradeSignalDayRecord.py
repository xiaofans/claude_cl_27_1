from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TradeSignalDayRecord(Base):
    __tablename__ = 'tradesignaldayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    tradeTime = Column(String(20))
    buyFreq = Column(String(20))
    supportPrice = Column(String(20))
    isReal = Column(String(20))
    def __init__(self,code,date,tradeTime,buyFreq,supportPrice,isReal):
        self.code = code
        self.date = date
        self.tradeTime = tradeTime
        self.buyFreq = buyFreq
        self.supportPrice = supportPrice
        self.isReal = isReal

