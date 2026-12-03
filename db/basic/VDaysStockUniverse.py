from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class VDaysStockUniverse(Base):

    __tablename__ = 'vdaysstockuniverse3'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    name = Column(String(20))
    date = Column(String(20))

    def __init__(self,code,name,date):
        self.code = code
        self.name = name
        self.date = date
