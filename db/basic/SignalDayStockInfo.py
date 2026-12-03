from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class SignalDayStockInfo(Base):

    __tablename__ = 'signaldaystockinfo33'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    freq = Column(String(20))
    score = Column(String(20))
    line_start =Column(String(120))
    line_end = Column(String(120))
    force_rate = Column(String(120))
    type = Column(String(20))

    def __init__(self,code,date,freq,score,line_start,line_end,force_rate,type):
        self.code = code
        self.date = date
        self.freq = freq
        self.score = score
        self.line_start = line_start
        self.line_end = line_end
        self.force_rate = force_rate
        self.type = type

