from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class MACDDayRecord(Base):
    __tablename__ = 'macddayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    freq = Column(String(20))
    date = Column(String(20))
    type = Column(String(200))
    def __init__(self,code,freq,date,type):
        self.code = code
        self.date = date
        self.freq = freq
        self.type = type