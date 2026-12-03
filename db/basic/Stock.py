from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

class Stock(Base):
    __tablename__ = 'stock'

    id = Column(Integer, primary_key=True)
    name = Column(String(20))
    code = Column(String(20))
    hangye = Column(String(100))

    def __init__(self,code,name,hangye):
        self.name = name
        self.code = code
        self.hangye = hangye


