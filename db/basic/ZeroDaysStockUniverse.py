from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class ZeroDaysStockUniverse(Base):

    __tablename__ = 'zerodaysstockuniverse3'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    name = Column(String(20))
    date = Column(String(20))
    zerodays = Column(String(20))
    startDate = Column(String(20))
    endDte = Column(String(20))
    freq = Column(String(20))
    type = Column(String(20))

    def __init__(self,code,name,date,zerodays,startDate,endDate,freq,type):
        self.code = code
        self.name = name
        self.date = date
        self.zerodays = zerodays
        self.startDate = startDate
        self.endDte = endDate
        self.freq = freq
        self.type = type