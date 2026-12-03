from sqlalchemy import Column, String, Date, Integer, Numeric
from db.common.base import Base

#日常记录
class ZSSNumDayRecord(Base):
    __tablename__ = 'zssnumdayrecord'

    id = Column(Integer, primary_key=True)
    code = Column(String(20))
    freq = Column(String(20))
    l1_freq = Column(String(20))
    l1_type = Column(String(20))
    date = Column(String(20))
    extend_zs_num = Column(String(20))
    new_zs_num = Column(String(20))
    is_all_down = Column(String(20))
    l1_down_rate = Column(String(20))
    def __init__(self,code,date,freq,l1_freq,l1_type,extend_zs_num,new_zs_num,is_all_down,l1_down_rate):
        self.code = code
        self.date = date
        self.freq = freq
        self.l1_freq = l1_freq
        self.l1_type = l1_type
        self.extend_zs_num = extend_zs_num
        self.new_zs_num = new_zs_num
        self.is_all_down = is_all_down
        self.l1_down_rate = l1_down_rate
