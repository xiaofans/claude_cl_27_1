from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class StockMACDUniverse(Base):

    __tablename__ = 'stockmacduniverse_t8'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    freq = Column(String(20))
    type = Column(String(20))
    stopLossPrice = Column(String(20))
    gxrank = Column(String(20))
    expectReturn = Column(String(20))
    maxLossRate = Column(String(20))
    isMock = Column(String(20))

    def __init__(self,code,date,freq,type,stopLossPrice,gxrank,expectReturn,maxLossRate,isMock):
        self.code = code
        self.date = date
        self.freq = freq
        self.type = type
        self.stopLossPrice = stopLossPrice
        self.gxrank = gxrank
        self.expectReturn = expectReturn
        self.maxLossRate = maxLossRate
        self.isMock = isMock
