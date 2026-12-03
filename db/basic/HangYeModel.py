from datetime import date
from db.common.base import  *
from db.basic.HangYe import HangYe
from sqlalchemy import and_,text

def create_hangye(hangyecode,hangyename,tshangyecode):
    session = session_factory()
    s1 = HangYe(hangyecode=hangyecode,hangyename=hangyename,tshangyecode=tshangyecode)
    session.add(s1)
    session.commit()
    session.close()

def get_hang_ye_list():
    session = session_factory()
    people_query = session.query(HangYe)
    session.close()
    return people_query.all()


def get_single_hang_ye(hangyecode):
    session = session_factory()
    people_query = session.query(HangYe).filter(HangYe.hangyecode == hangyecode)
    session.close()
    return people_query.all()

def delete_single_hang_ye(hangyecode):
    session = session_factory()
    session.query(HangYe).filter(
        and_(HangYe.hangyecode == hangyecode)).delete()
    session.commit()

def delete_all_hangye():
    session = session_factory()
    session.query(HangYe).delete()
    session.commit()



if __name__ == "__main__":
    pass