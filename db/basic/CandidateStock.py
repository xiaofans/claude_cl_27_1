from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class CandidateStock(Base):
    __tablename__ = 'condidatestock2'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    cadidateDate = Column(String(20))
    type = Column(String(20))
    subType = Column(String(20))
    freq = Column(String(20))
    closePrice=Column(Text)
    macd=Column(Text)
    volumn=Column(Text)
    newClosePrice = Column(Text)
    newMacd = Column(Text)
    newVolumn=Column(Text)
    sub30ZSStartTime = Column(Text)
    sub30ZSEndTime = Column(Text)
    sub30ZSInfo = Column(Text)

    sub15ZSStartTime = Column(Text)
    sub15ZSEndTime = Column(Text)
    sub15ZSInfo = Column(Text)

    sub05ZSStartTime = Column(Text)
    sub05ZSEndTime = Column(Text)
    sub05ZSInfo = Column(Text)



    def __init__(self,cadidateDate,code,date,type,subType,freq,closePrice,macd,volumn,newClosePrice,newMacd,newVolumn,sub30ZSStartTime,sub30ZSEndTime,sub30ZSInfo,sub15ZSStartTime,sub15ZSEndTime,sub15ZSInfo,sub05ZSStartTime,sub05ZSEndTime,sub05ZSInfo):
        self.cadidateDate = cadidateDate
        self.code = code
        self.date = date
        self.type = type
        self.subType = subType
        self.freq = freq
        self.closePrice = closePrice
        self.macd = macd
        self.volumn = volumn
        self.newClosePrice = newClosePrice
        self.newMacd = newMacd
        self.newVolumn = newVolumn
        self.sub30ZSStartTime = sub30ZSStartTime
        self.sub30ZSEndTime = sub30ZSEndTime
        self.sub30ZSInfo = sub30ZSInfo
        self.sub15ZSStartTime = sub15ZSStartTime
        self.sub15ZSEndTime = sub15ZSEndTime
        self.sub15ZSInfo = sub15ZSInfo
        self.sub05ZSStartTime = sub05ZSStartTime
        self.sub05ZSEndTime = sub05ZSEndTime
        self.sub05ZSInfo = sub05ZSInfo
