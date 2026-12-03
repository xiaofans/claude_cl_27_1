from sqlalchemy import Column, String, Integer,Text

from db.common.base import Base


#日常记录
class YQDailyTradeStockInfo(Base):
    __tablename__ = 'yqdailytradestockinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    tradeDate = Column(String(20))
    tradeType = Column(String(20))
    tradeTime = Column(String(20))
    tradeId = Column(Integer)
    def __init__(self,code,tradeDate,tradeType,tradeTime,tradeId):
        self.code = code
        self.tradeDate = tradeDate
        self.tradeType = tradeType
        self.tradeTime = tradeTime
        self.tradeId = tradeId