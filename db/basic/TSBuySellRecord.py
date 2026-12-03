from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class TSBuySellRecord(Base):
    __tablename__ = 'tsbuysellrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    type = Column(String(20))
    subType = Column(String(20))
    sPrice = Column(String(20))
    remark = Column(String(250))

    def __init__(self,code,date,type,subType,sPrice,remark):
        self.code = code
        self.date = date
        self.type = type
        self.subType = subType
        self.sPrice = sPrice
        self.remark = remark

