from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class CLDayStockInfo(Base):

    __tablename__ = 'cldaystockinfo'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    freq = Column(String(20))
    lines = Column(Text)
    pro_a = Column(Text)
    tails = Column(Text)
    others = Column(Text)

    def __init__(self,code,date,freq,lines,pro_a,tails,others):
        self.code = code
        self.date = date
        self.freq = freq
        self.lines = lines
        self.pro_a = pro_a
        self.tails = tails
        self.others = others

