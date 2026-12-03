from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class HXStockRecord(Base):
    __tablename__ = 'hxstockrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    rise = Column(String(20))
    subType = Column(String(20))

    def __init__(self,code,date,rise,subType):
        self.code = code
        self.date = date
        self.rise = rise
        self.subType = subType

