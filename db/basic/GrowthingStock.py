from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class GrowthingStock(Base):
    __tablename__ = 'growingthingstock'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    buyDate = Column(String(20))
    buyClosePrice = Column(String(20))
    curDate = Column(String(20))
    newClosePrice = Column(String(20))
    type = Column(String(20))
    subType = Column(String(20))
    freq = Column(String(20))
    macd = Column(Text)




    def __init__(self,code,buyDate,curDate,type,subType,freq,macd,buyClosePrice,newClosePrice):
        self.code = code
        self.buyDate = buyDate
        self.curDate = curDate
        self.type = type
        self.subType = subType
        self.freq = freq
        self.macd = macd
        self.buyClosePrice=buyClosePrice
        self.newClosePrice=newClosePrice

