from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockUniverse25(Base):

    __tablename__ = 'twolevelstockuniverse58'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    type = Column(String(20))
    freq = Column(String(20))
    date = Column(String(20))
    l0Trend = Column(String(20))
    l0First3Buy = Column(String(20))
    l1LastZSSize = Column(String(20))
    l1Rise = Column(String(20))
    l1GrowLineSize = Column(String(20))
    l1GrowZSSize = Column(String(20))
    l1UpForce = Column(String(20))
    l2Signal = Column(String(20))
    l2GrowType = Column(String(20))
    l2GrowLineSize = Column(String(20))
    l2GrowZSSize = Column(String(20))
    macdNearZero = Column(String(20))
    l2BCRate = Column(Text)
    l2MacdSignal=Column(Text)
    l2LastMacd = Column(Text)
    l1DifCrossZeroTimes = Column(Text)
    l1DifCrossZeroLastTime = Column(Text)
    checkBuySignal = Column(Text)
    l1MacdGoldDifAboveZeroTimes = Column(Text)
    l1MacdGoldDifAboveZeroLastTime = Column(Text)
    lineMacdArea = Column(Text)
    bcLines = Column(Text)
    trendLineMacdArea = Column(Text)
    trendBcLines = Column(Text)
    upNotbcLines = Column(Text)
    upLineMacdArea = Column(Text)
    upNotbcLinesSize = Column(String(20))
    l2LastLineTrend = Column(String(20))
    l2LastUpLineStartPrice = Column(String(20))
    l2LastLineFinished = Column(String(20))
    l2UpGrowLineSize = Column(String(20))
    l2UpGrowZSSize = Column(String(20))
    l2TwoZSDown = Column(String(20))
    l2TwoZSUp = Column(String(20))


    def __init__(self,code,date,type,freq,l1Rise,l1GrowLineSize,l1GrowZSSize,l1UpForce,l2Signal,l2GrowType,l2GrowLineSize,l2GrowZSSize,macdNearZero,l2BCRate,l2MacdSignal,l2LastMacd,l0Trend,l0First3Buy,l1LastZSSize,l1DifCrossZeroTimes,l1DifCrossZeroLastTime,checkBuySignal,
                 l1MacdGoldDifAboveZeroTimes,l1MacdGoldDifAboveZeroLastTime,lineMacdArea,bcLines,trendLineMacdArea,trendBcLines,upNotbcLines,upLineMacdArea,upNotbcLinesSize,l2LastLineTrend,l2LastUpLineStartPrice,l2LastLineFinished,l2UpGrowLineSize,l2UpGrowZSSize,l2TwoZSDown,l2TwoZSUp):
        self.code = code
        self.date = date
        self.type = type
        self.freq = freq
        self.l1Rise = l1Rise
        self.l1GrowLineSize = l1GrowLineSize
        self.l1GrowZSSize = l1GrowZSSize
        self.l1UpForce = l1UpForce
        self.l2Signal = l2Signal
        self.l2GrowType = l2GrowType
        self.l2GrowLineSize = l2GrowLineSize
        self.l2GrowZSSize = l2GrowZSSize
        self.macdNearZero = macdNearZero
        self.l2BCRate = l2BCRate
        self.l2MacdSignal = l2MacdSignal
        self.l2LastMacd = l2LastMacd
        self.l0Trend = l0Trend
        self.l0First3Buy = l0First3Buy
        self.l1LastZSSize = l1LastZSSize
        self.l1DifCrossZeroTimes = l1DifCrossZeroTimes
        self.l1DifCrossZeroLastTime = l1DifCrossZeroLastTime
        self.checkBuySignal = checkBuySignal
        self.l1MacdGoldDifAboveZeroTimes = l1MacdGoldDifAboveZeroTimes
        self.l1MacdGoldDifAboveZeroLastTime = l1MacdGoldDifAboveZeroLastTime
        self.lineMacdArea = lineMacdArea
        self.bcLines = bcLines
        self.trendLineMacdArea = trendLineMacdArea
        self.trendBcLines = trendBcLines
        self.upNotbcLines = upNotbcLines
        self.upLineMacdArea = upLineMacdArea
        self.upNotbcLinesSize = upNotbcLinesSize
        self.l2LastLineTrend = l2LastLineTrend
        self.l2LastUpLineStartPrice = l2LastUpLineStartPrice
        self.l2LastLineFinished = l2LastLineFinished
        self.l2UpGrowLineSize = l2UpGrowLineSize
        self.l2UpGrowZSSize = l2UpGrowZSSize
        self.l2TwoZSDown = l2TwoZSDown
        self.l2TwoZSUp = l2TwoZSUp


