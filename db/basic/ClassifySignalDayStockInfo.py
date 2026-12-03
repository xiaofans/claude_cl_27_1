from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class ClassifySignalDayStockInfo(Base):

    __tablename__ = 'classifysignaldaystockinfo2'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    freq = Column(String(20))
    kind = Column(String(20))

    def __init__(self,code,date,freq,kind):
        self.code = code
        self.date = date
        self.freq = freq
        self.kind = kind

