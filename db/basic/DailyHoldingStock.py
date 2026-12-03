from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class DailyHoldingStock(Base):
    __tablename__ = 'dailyholdingstock2'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    suppPrice = Column(String(20))
    type = Column(String(20))
    def __init__(self,code,date,suppPrice,type):
        self.code = code
        self.date = date
        self.suppPrice = suppPrice
        self.type = type

