from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class HangYe(Base):
    __tablename__ = 'hangye'

    id = Column(Integer, primary_key=True)
    hangyecode = Column(String(20))
    hangyename = Column(String(200))
    tshanguecode =  Column(String(20))

    def __init__(self,hangyecode,hangyename,tshangyecode):
        self.hangyecode = hangyecode
        self.hangyename = hangyename
        self.tshanguecode = tshangyecode

