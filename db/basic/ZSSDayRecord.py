from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class ZSSDayRecord(Base):
    __tablename__ = 'zssdayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    freq = Column(String(20))
    date = Column(String(20))
    state = Column(String(20))
    zd = Column(String(20))
    dd = Column(String(20))
    zg = Column(String(20))
    gg = Column(String(20))
    def __init__(self,code,date,freq,state,zd,dd,zg,gg):
        self.code = code
        self.date = date
        self.freq = freq
        self.state = state
        self.zd = zd
        self.dd = dd
        self.zg = zg
        self.gg = gg
