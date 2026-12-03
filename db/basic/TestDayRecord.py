from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class TestDayRecord(Base):
    __tablename__ = 'testdayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    type = Column(String(20))
    subType = Column(String(20))
    level = Column(String(20))
    remark = Column(String(250))

    def __init__(self,code,date,type,subType,level,remark):
        self.code = code
        self.date = date
        self.type = type
        self.subType = subType
        self.remark = remark
        self.level = level

