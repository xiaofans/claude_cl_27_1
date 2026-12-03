from datetime import date
from db.common.base import  *
from db.basic.QSStockRecord import QSStockRecord
from sqlalchemy import and_,text
def create_qs_stock_record(code,name,date,hybk,remark):
    session = session_factory()
    s1 = QSStockRecord(code=code,name=name,date=date,hybk=hybk,remark=remark)
    session.add(s1)
    session.commit()
    session.close()

def get_qs_stock_list(date):
    session = session_factory()
    people_query = session.query(QSStockRecord).filter(and_(QSStockRecord.date == date))
    session.close()
    return people_query.all()


def delete_qs_stock_date(date):
    session = session_factory()
    session.delete(QSStockRecord).filter(and_(QSStockRecord.date == date))
    session.commit()


if __name__ == "__main__":
    print('')
