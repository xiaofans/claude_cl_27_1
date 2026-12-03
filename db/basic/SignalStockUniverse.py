from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class SignalStockUniverse(Base):

    __tablename__ = 'signalstockuniversetyq21'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    type = Column(String(20))
    freq = Column(String(20))
    stime = Column(String(20))
    growType = Column(String(20))

    def __init__(self,code,date,type,freq,stime,growType):
        self.code = code
        self.date = date
        self.type = type
        self.freq = freq
        self.stime = stime
        self.growType = growType
