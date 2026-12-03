from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class ZBSPointL3DayRecord(Base):
    __tablename__ = 'zbspointl3dayrecord5'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    trade_type = Column(String(20))
    freq = Column(String(20))
    trade_time = Column(String(50))
    last_line = Column(Text)
    pre_line = Column(Text)
    trade_price = Column(String(20))
    trade_line_area1 = Column(String(20))
    trade_line_area2 = Column(String(20))
    trade_bc_percent = Column(String(20))
    support_price = Column(String(20))




    def __init__(self,code,date,trade_type,freq,trade_time,last_line,pre_line,trade_price,trade_line_area1,trade_line_area2,trade_bc_percent,support_price):
        self.code = code
        self.date = date
        self.trade_type = trade_type
        self.freq = freq
        self.trade_time = trade_time
        self.last_line = last_line
        self.pre_line = pre_line
        self.trade_price = trade_price
        self.trade_line_area1 = trade_line_area1
        self.trade_line_area2 = trade_line_area2
        self.trade_bc_percent = trade_bc_percent
        self.support_price = support_price
