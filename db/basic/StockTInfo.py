from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class StockTInfo(Base):
    __tablename__ = 'stocktinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    tBeforeAmount = Column(String(20))
    tStartDate = Column(String(20))
    tSellPrice = Column(String(20))
    tBuyPrice = Column(String(20))
    tState = Column(String(20))

    def __init__(self,code,tBeforeAmount,tStartDate,tSellPrice,tBuyPrice,tState):
        self.code = code
        self.type = type
        self.tBeforeAmount = tBeforeAmount
        self.tStartDate = tStartDate
        self.tSellPrice = tSellPrice
        self.tBuyPrice = tBuyPrice
        self.tState = tState

