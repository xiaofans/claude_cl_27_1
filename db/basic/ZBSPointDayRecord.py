from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class ZBSPointDayRecord(Base):
    __tablename__ = 'zbspointdayrecord2'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    l1_freq = Column(String(20))
    l2_freq = Column(String(20))
    l1_type = Column(String(20))
    l2_type = Column(String(20))
    near_zero_days_count = Column(String(20))

    def __init__(self,code,date,l1_freq,l2_freq,l1_type,l2_type,near_zero_days_count):
        self.code = code
        self.date = date
        self.l1_freq = l1_freq
        self.l2_freq = l2_freq
        self.l1_type = l1_type
        self.l2_type = l2_type
        self.near_zero_days_count = near_zero_days_count