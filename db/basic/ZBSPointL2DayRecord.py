from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class ZBSPointL2DayRecord(Base):
    __tablename__ = 'zbspointl2dayrecordjq2'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    buy_type = Column(String(20))

    def __init__(self,code,date,buy_type):
        self.code = code
        self.date = date
        self.buy_type = buy_type