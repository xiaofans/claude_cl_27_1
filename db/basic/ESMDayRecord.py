from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#东方财富 记录
class ESMDayRecord(Base):
    __tablename__ = 'esmdayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    type = Column(String(20))
    subType = Column(String(20))
    remark = Column(String(250))

    def __init__(self,code,date,type,subType,remark):
        self.code = code
        self.date = date
        self.type = type
        self.subType = subType
        self.remark = remark

