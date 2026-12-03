from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockUniverseyq(Base):

    __tablename__ = 'twoLevelttockuniverseyq11'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    filterMode = Column(String(20))
    supportPrice = Column(String(20))
    tradeTime = Column(String(100))
    tradePrice = Column(String(20))
    l1freq = Column(String(20))
    l2freq = Column(String(20))
    l2signal = Column(String(20))
    l2areasignal = Column(String(200))
    l3freq = Column(String(20))
    l1type = Column(String(20))
    l2GrowLineSize = Column(String(20))
    l2GrowZSSize = Column(String(20))
    l3signal = Column(String(20))
    l4signal = Column(String(20))
    breakLines = Column(String(20))
    growLines = Column(String(20))
    macdNearoZeroType = Column(String(20))
    downRate = Column(String(20))
    macdNearoZeroType2 = Column(String(200))
    ismacdNearZero = Column(String(20))
    znum = Column(String(20))


    def __init__(self,code,date,filterMode,supportPrice,tradeTime,tradePrice,l1freq,l2freq,l2signal,l3freq,l1type,l2GrowLineSize,l2GrowZSSize,l3signal,l4signal,l2areasignal,breakLines,growLines,macdNearZeroType,downRate,macdNearoZeroType2,ismacdNearZero,znum):
        self.code = code
        self.date = date
        self.filterMode = filterMode
        self.supportPrice = supportPrice
        self.tradeTime = tradeTime
        self.tradePrice = tradePrice
        self.l1type = l1type
        self.l1freq = l1freq
        self.l2freq = l2freq
        self.l3freq = l3freq
        self.l2signal = l2signal
        self.l2GrowLineSize = l2GrowLineSize
        self.l2GrowZSSize = l2GrowZSSize
        self.l3signal = l3signal
        self.l4signal = l4signal
        self.l2areasignal = l2areasignal
        self.breakLines = breakLines
        self.growLines = growLines
        self.macdNearoZeroType = macdNearZeroType
        self.downRate = downRate
        self.macdNearoZeroType2 = macdNearoZeroType2
        self.ismacdNearZero = ismacdNearZero
        self.znum = znum
