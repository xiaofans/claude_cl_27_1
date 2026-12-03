from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class DailyOperateLog(Base):
    __tablename__ = 'dailyoperatelogs'

    id = Column(Integer, primary_key=True)
    date = Column(String(20))
    log = Column(String(1000))

    def __init__(self,date,log):
        self.date = date
        self.log = log