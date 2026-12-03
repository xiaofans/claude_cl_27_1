from sqlalchemy import Column, String, Date, Integer, Numeric,Text
from db.common.base import Base

#日常记录
class TransferUniverseInfo(Base):

    __tablename__ = 'transferuniverseinfo5'

    id = Column(Integer, primary_key=True)
    transferDate = Column(String(20))

    def __init__(self,transferDate):
        self.transferDate = transferDate
