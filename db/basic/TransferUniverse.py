from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TransferUniverse(Base):

    __tablename__ = 'transferuniverse26'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    filter_kind_date = Column(String(20))
    freq = Column(String(20))
    type = Column(String(20))
    kind = Column(String(20))
    info = Column(Text)

    def __init__(self,code,date,filter_kind_date,freq,type,kind,info):
        self.code = code
        self.date = date
        self.filter_kind_date = filter_kind_date
        self.freq = freq
        self.type = type
        self.kind = kind
        self.info = info

