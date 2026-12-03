from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockUniverse3(Base):

    __tablename__ = 'twolevelstockuniverse31'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    type = Column(String(20))
    freq = Column(String(20))
    date = Column(String(20))
    l2signal = Column(String(20))
    growType = Column(String(20))
    growLineSize = Column(String(20))
    growZSSize = Column(String(20))
    featureText = Column(Text)
    def __init__(self,code,date,type,freq,l2signal,growType,growLineSize,growZSSize,featureText):
        self.code = code
        self.date = date
        self.type = type
        self.freq = freq
        self.l2signal = l2signal
        self.growType = growType
        self.growLineSize = growLineSize
        self.growZSSize = growZSSize
        self.featureText = featureText

