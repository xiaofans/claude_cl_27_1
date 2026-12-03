from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class DailyRankStock(Base):
    __tablename__ = 'dailyrankstocks33'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    rank = Column(Integer)
    type = Column(String(20))
    freq = Column(String(20))

    def __init__(self,code,date,rank,freq,type):
        self.code = code
        self.date = date
        self.rank = rank
        self.type = type
        self.freq = freq

