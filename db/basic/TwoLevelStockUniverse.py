from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockUniverse(Base):

    __tablename__ = 'twolevelstockuniverse'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    l1date = Column(String(20))
    l2date = Column(String(20))
    l1freq = Column(String(20))
    l2freq = Column(String(20))
    l1type = Column(String(20))
    l2type = Column(String(20))
    date = Column(String(20))
    l2SupportPrice = Column(String(20))
    l2zszg = Column(String(20))
    l2zszd = Column(String(20))
    l2zsdd = Column(String(20))
    l2zsgg = Column(String(20))
    wfreq = Column(String(20))
    wstate = Column(String(20))
    def __init__(self,code,date,l1date,l2date,l1freq,l2freq,l1type,l2type,l2SupportSprice,l2zszg,l2zszd,l2zsdd,l2zsgg,wfreq,wstate):
        self.code = code
        self.date = date
        self.l1date = l1date
        self.l2date = l2date
        self.l1freq = l1freq
        self.l2freq = l2freq
        self.l1type = l1type
        self.l2type = l2type
        self.l2SupportPrice = l2SupportSprice
        self.l2zszg = l2zszg
        self.l2zszd = l2zszd
        self.l2zsdd = l2zsdd
        self.l2zsgg = l2zsgg
        self.wfreq = wfreq
        self.wstate = wstate
