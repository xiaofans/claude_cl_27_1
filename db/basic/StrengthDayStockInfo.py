from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class StrengthDayStockInfo(Base):

    __tablename__ = 'strengthdaystockinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    weak = Column(Integer)

    def __init__(self,code,date,weak):
        self.code = code
        self.date = date
        self.weak = weak

