from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TwoLevelStockSignal(Base):

    __tablename__ = 'twolevelstocksignal3'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    type = Column(String(20))
    freql1 = Column(String(20))
    freql2  =  Column(String(20))
    zstrendl2 = Column(String(20))
    linetrendl2 = Column(String(20))
    l1date = Column(String(20))

    def __init__(self,code,date,type,freql1,freql2,zstrendl2,linetrendl2,l1date):
        self.code = code
        self.date = date
        self.type = type
        self.freql1 = freql1
        self.freql2 = freql2
        self.zstrendl2 = zstrendl2
        self.linetrendl2 = linetrendl2
        self.l1date = l1date