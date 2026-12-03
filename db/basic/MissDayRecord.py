from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class MissDayRecord(Base):
    __tablename__ = 'missdayrecord'

    id = Column(Integer, primary_key=True)
    missDate = Column(String(20))
    def __init__(self,missDate):
        self.missDate = missDate
