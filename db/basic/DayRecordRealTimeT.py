from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class DayRecordRealTimeT(Base):
    __tablename__ = 'dayrecordrealtimet'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    type = Column(String(20))
    subType = Column(String(20))
    freq = Column(String(20))
    weiInfo = Column(Text)
    remark = Column(String(250))

    def __init__(self,code,date,type,subType,freq,weiInfo,remark):
        self.code = code
        self.date = date
        self.type = type
        self.subType = subType
        self.freq = freq
        self.weiInfo = weiInfo
        self.remark = remark

