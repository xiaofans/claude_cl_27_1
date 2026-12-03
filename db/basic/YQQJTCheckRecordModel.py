from db.common.base import  *
from db.basic.YQQJTCheckRecord import YQQJTCheckRecord
from sqlalchemy import and_,text

def add_qjt_check_record(code,date,filterMode,l1freq,l2freq,l3freq):
    session = session_factory()
    s1 = YQQJTCheckRecord(code=code,date=date,filterMode=filterMode,l1freq=l1freq,l2freq=l2freq,l3freq=l3freq)
    session.add(s1)
    session.commit()
    session.close()


def clean_qjt_check_record():
    session = session_factory()
    session.query(YQQJTCheckRecord).delete()
    session.commit()

def get_qjt_check_record_list(date,filterMode):
    session = session_factory()
    people_query = session.query(YQQJTCheckRecord).filter(
        and_(YQQJTCheckRecord.date == date,YQQJTCheckRecord.filterMode == filterMode))
    session.close()
    return people_query.all()


if __name__ == "__main__":
    print('1111')
