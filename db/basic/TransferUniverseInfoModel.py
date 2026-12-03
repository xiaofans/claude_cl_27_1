from datetime import date
from db.common.base import  *
from db.basic.TransferUniverseInfo import TransferUniverseInfo
from sqlalchemy import and_,text

def create_transfer_date(date):
    session = session_factory()
    s1 = TransferUniverseInfo(transferDate=date)
    session.add(s1)
    session.commit()
    session.close()


def get_transfer_date():
    session = session_factory()
    sql = "SELECT * FROM transferuniverseinfo5  ORDER BY transferDate DESC"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result




if __name__ == "__main__":
   print('1')

