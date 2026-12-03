from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class MyHoldStockInfo(Base):
    __tablename__ = 'myholdstockinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    buyDate = Column(String(20))
    type = Column(String(20))
    def __init__(self,code,type,buyDate):
        self.code = code
        self.type = type
        self.buyDate = buyDate

