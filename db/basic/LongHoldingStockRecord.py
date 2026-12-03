from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class LongHoldingStockRecord(Base):
    __tablename__ = 'longholdingstockrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))


    def __init__(self,code):
        self.code = code

