from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockUniverse2(Base):

    __tablename__ = 'twolevelstockuniversetyq26'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    growInfo = Column(Text)
    growType = Column(String(20))
    clsignal = Column(String(200))
    growSize = Column(String(20))
    l1freq = Column(String(20))
    l1signal = Column(String(20))
    l2freq = Column(String(20))
    l2signal = Column(String(20))
    l3freq = Column(String(20))
    l1type = Column(String(20))
    l1date  = Column(String(20))
    clsignal2 = Column(String(200))
    clsignal3 = Column(String(200))
    downRate = Column(String(20))
    l3zsFinished = Column(String(20))
    macdNearZero = Column(String(20))
    growLineSize = Column(String(20))
    l3zsTrend = Column(String(20))
    macdNearZero2 = Column(String(20))
    macdGoldCross = Column(String(20))

    def __init__(self,code,date,l1date,l1type,l1freq,l2freq,l3freq,growInfo,growType,clsignal2,growSize,clsignal,clsignal3,downRate,l3zsFinished,macdNearZero,macdNearZero2,growLineSize,l3zsTrend,l2signal,l1signal,macdGoldCross):
        self.code = code
        self.date = date
        self.l1date = l1date
        self.l1freq = l1freq
        self.l1signal = l1signal
        self.l2freq = l2freq
        self.l2signal = l2signal
        self.l1type = l1type
        self.l3freq = l3freq
        self.growInfo = growInfo
        self.growSize = growSize
        self.growType = growType
        self.clsignal2 = clsignal2
        self.clsignal = clsignal
        self.clsignal3 = clsignal3
        self.downRate = downRate
        self.l3zsFinished = l3zsFinished
        self.macdNearZero = macdNearZero
        self.macdNearZero2 = macdNearZero2
        self.growLineSize = growLineSize
        self.l3zsTrend = l3zsTrend
        self.macdGoldCross = macdGoldCross