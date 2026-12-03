from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class Task(Base):
    __tablename__ = 'task'

    id = Column(Integer, primary_key=True)
    year = Column(Integer)
    month = Column(Integer)
    freq = Column(String(20))
    date = Column(String(20))
    doneCount = Column(Integer)


    def __init__(self,year,month,date,freq,doneCount):
        self.year = year
        self.month = month
        self.date = date
        self.freq = freq
        self.doneCount =doneCount

