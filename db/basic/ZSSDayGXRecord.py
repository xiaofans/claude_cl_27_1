from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class ZSSDayGXRecord(Base):
    __tablename__ = 'zssdaygxrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    date = Column(String(20))
    gx = Column(String(20))
    def __init__(self,code,date,gx):
        self.code = code
        self.date = date
        self.gx = gx