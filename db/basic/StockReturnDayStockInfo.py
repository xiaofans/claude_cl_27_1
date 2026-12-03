from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class StockReturnDayStockInfo(Base):

    __tablename__ = 'stockreturndaystockinfo3'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    buydate = Column(String(20))
    selldate = Column(String(20))
    kind = Column(String(20))
    freq = Column(String(20))
    tradereturn = Column(String(20))

    def __init__(self,code,buydate,selldate,kind,freq,tradereturn):
        self.code = code
        self.buydate = buydate
        self.selldate = selldate
        self.kind = kind
        self.freq = freq
        self.tradereturn = tradereturn

