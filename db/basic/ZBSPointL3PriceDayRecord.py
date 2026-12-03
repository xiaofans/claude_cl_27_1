from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class ZBSPointL3PriceDayRecord(Base):
    __tablename__ = 'zbspointl3pricedayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    support_price = Column(String(20))
    target_price = Column(String(20))
    is_zs_finished = Column(String(20))

    def __init__(self,code,date,support_price,target_price,is_zs_finished):
        self.code = code
        self.date = date
        self.support_price = support_price
        self.target_price = target_price
        self.is_zs_finished = is_zs_finished