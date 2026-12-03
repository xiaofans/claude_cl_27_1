from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class YQQJTCheckRecord(Base):
    __tablename__ = 'yqqjtcheckrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    filterMode = Column(String(20))
    l1freq = Column(String(20))
    l2freq = Column(String(20))
    l3freq = Column(String(20))

    def __init__(self,code,date,filterMode,l1freq,l2freq,l3freq):
        self.code = code
        self.date = date
        self.filterMode = filterMode
        self.l1freq = l1freq
        self.l2freq = l2freq
        self.l3freq = l3freq
