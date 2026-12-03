from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class DailyHoldingMoneyAmount(Base):
    __tablename__ = 'dailyholdingmoneyamount'

    id = Column(Integer, primary_key=True)
    date = Column(String(20))
    total = Column(Integer)
    available = Column(Integer)

    def __init__(self,date,total,available):
        self.date = date
        self.total = total
        self.available = available
