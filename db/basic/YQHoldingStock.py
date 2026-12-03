from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class YQHoldingStock(Base):
    __tablename__ = 'yqholdingstock'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    buyDate = Column(String(20))
    supportPrice = Column(String(20))
    type = Column(String(20))
    signal = Column(String(20))
    signalMark = Column(String(20))
    def __init__(self,code,buyDate,supportPrice,type,signal,signalMark):
        self.code = code
        self.buyDate = buyDate
        self.supportPrice = supportPrice
        self.type = type
        self.signal = signal
        self.signalMark = signalMark

