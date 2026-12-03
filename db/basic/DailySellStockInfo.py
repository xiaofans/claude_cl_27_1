from sqlalchemy import Column, String, Integer

from db.common.base import Base


#日常记录
class DailySellStockInfo(Base):
    __tablename__ = 'dailysellstockinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    calDate = Column(String(20))
    shouldSell = Column(String(20))
    def __init__(self,code,calDate,shouldSell):
        self.code = code
        self.calDate = calDate
        self.shouldSell = shouldSell
