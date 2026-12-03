from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class DailyStockHangYe(Base):
    __tablename__ = 'dailystockhangye'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    hangyecode = Column(String(20))
    hangyename = Column(String(200))

    def __init__(self,code,date,hangyecode,hangyename):
        self.code = code
        self.date = date
        self.hangyecode = hangyecode
        self.hangyename = hangyename

