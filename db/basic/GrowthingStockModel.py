from datetime import date
from db.common.base import  *
from db.basic.GrowthingStock import GrowthingStock
from sqlalchemy import and_,text

#session.query(User).filter(User.name == "squidward").\
#    update({"name": "spongebob"}, synchronize_session="fetch")

#https://docs.sqlalchemy.org/en/14/orm/session_basics.html
def create_growthing_stock(code,buyDate,curDate,type,subType,freq,macd,buyClosePrice,newClosePrice):
    session = session_factory()
    s1 = GrowthingStock(code, buyDate, curDate, type, subType, freq, macd,str(buyClosePrice),str(newClosePrice)
                        )
    session.add(s1)
    session.commit()
    session.close()


def clean_candidate_stock():
    session = session_factory()
    session.query(GrowthingStock).delete()
    session.commit()

def get_growthing_stock(code,curDate):
    session = session_factory()
    people_query = session.query(GrowthingStock).filter(
        and_(GrowthingStock.code == code,GrowthingStock.curDate == curDate))
    session.close()
    return people_query.all()

def get_growthing_stock_list_by_date(curDate):
    session = session_factory()
    sql = "SELECT * FROM growingthingstock WHERE curDate= '"+ str(curDate) +"' group by code"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


if __name__ == "__main__":
    print('1111')
