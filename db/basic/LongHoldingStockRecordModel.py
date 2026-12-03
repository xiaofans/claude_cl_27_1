from datetime import date
from db.common.base import  *
from db.basic.LongHoldingStockRecord import LongHoldingStockRecord
from sqlalchemy import and_,text
def create_long_holding_stock_record(code):
    session = session_factory()
    s1 = LongHoldingStockRecord(code=code)
    session.add(s1)
    session.commit()
    session.close()

def get_long_holding_stock_list():
    session = session_factory()
    people_query = session.query(LongHoldingStockRecord)
    session.close()
    return people_query.all()


def delete_qs_stock_date():
    session = session_factory()
    session.delete(LongHoldingStockRecord)
    session.commit()


if __name__ == "__main__":
    create_long_holding_stock_record('603123.sh')
