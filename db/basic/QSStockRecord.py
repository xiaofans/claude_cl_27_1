from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class QSStockRecord(Base):
    __tablename__ = 'qsstockrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    name = Column(String(20))
    date = Column(String(20))
    hybk = Column(String(100))
    remark = Column(Text)

    def __init__(self,code,name,date,hybk,remark):
        self.code = code
        self.name = name
        self.date = date
        self.hybk = hybk
        self.remark = remark

