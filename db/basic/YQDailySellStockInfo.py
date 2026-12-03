from sqlalchemy import Column, String, Integer,Text

from db.common.base import Base


#日常记录
class YQDailySellStockInfo(Base):
    __tablename__ = 'yqdailysellstockinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    tradeDate = Column(String(20))
    sellType = Column(String(20))
    sellTime = Column(String(20))
    sellReason = Column(String(20))
    sellLine = Column(Text)
    freq = Column(String(20))
    #sellType 1.seg_sell 2.low zd 3. low seg start price 4.sell3
    def __init__(self,code,tradeDate,sellType,sellTime,sellReason,sellLine,freq):
        self.code = code
        self.sellType = sellType
        self.sellTime = sellTime
        self.sellReason = sellReason
        self.tradeDate = tradeDate
        self.sellLine = sellLine
        self.freq = freq