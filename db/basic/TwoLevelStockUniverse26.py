from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockUniverse26(Base):

    __tablename__ = 'twolevelstockuniverse63'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    type = Column(String(20))
    freq = Column(String(20))
    date = Column(String(20))
    downLineSize = Column(String(20))
    downZSSize = Column(String(20))
    lastDownZS = Column(Text)
    lastDownZSZG = Column(Text)

    upLineSize = Column(String(20))
    upZSSize = Column(String(20))
    firstUpZS = Column(Text)
    firstUpZSZD = Column(Text)

    closePrice = Column(String(20))
    closeDate = Column(String(20))

    trend = Column(String(20))
    upRise = Column(String(20))
    oneMinuteSignal = Column(String(20))
    fiveMinuteSignal = Column(String(20))
    startPrice = Column(String(20))
    lastZS = Column(Text)
    isEnterZSLineGG = Column(String(20))
    lastL2LineTrend = Column(String(20))
    checkBuySignal = Column(String(20))
    lastZSSize = Column(String(20))
    def __init__(self,code,date,type,freq,downLineSize,downZSSize,lastDownZS,lastDownZSZG,upLineSize,upZSSize,firstUpZS,firstUpZSZD,closePrice,closeDate,trend,upRise,oneMinuteSignal,fiveMinuteSignal,startPrice,lastZS,isEnterZSLineGG,lastL2LineTrend,checkBuySignal,lastZSSize):
        self.code = code
        self.date = date
        self.type = type
        self.freq = freq
        self.date = date
        self.downLineSize = downLineSize
        self.downZSSize = downZSSize
        self.lastDownZS = lastDownZS
        self.lastDownZSZG = lastDownZSZG

        self.upLineSize = upLineSize
        self.upZSSize = upZSSize
        self.firstUpZS = firstUpZS
        self.firstUpZSZD = firstUpZSZD
        self.closePrice = closePrice
        self.closeDate = closeDate
        self.trend = trend
        self.upRise = upRise
        self.oneMinuteSignal = oneMinuteSignal
        self.fiveMinuteSignal = fiveMinuteSignal
        self.startPrice = startPrice
        self.lastZS = lastZS
        self.isEnterZSLineGG = isEnterZSLineGG
        self.lastL2LineTrend = lastL2LineTrend
        self.checkBuySignal = checkBuySignal
        self.lastZSSize = lastZSSize




