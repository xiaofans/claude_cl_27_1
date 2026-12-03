from datetime import date
from db.common.base import  *
from db.basic.CandidateStock import CandidateStock
from sqlalchemy import and_,text

#session.query(User).filter(User.name == "squidward").\
#    update({"name": "spongebob"}, synchronize_session="fetch")

#https://docs.sqlalchemy.org/en/14/orm/session_basics.html
def create_candidate_stock(cadidateDate,code,date,type,subType,freq,closePrice,macd,volumn,newClosePrice,newMacd,newVolumn,sub30ZSStartTime,sub30ZSEndTime,sub30ZSInfo,sub15ZSStartTime,sub15ZSEndTime,sub15ZSInfo,sub05ZSStartTime,sub05ZSEndTime,sub05ZSInfo):
    session = session_factory()
    s1 = CandidateStock(cadidateDate=cadidateDate,code=code, date=date, type=type, subType= subType, freq=freq, closePrice=closePrice, macd=macd, volumn=volumn,
                        newClosePrice=newClosePrice,newMacd=newMacd, newVolumn=newVolumn,
                        sub30ZSStartTime=sub30ZSStartTime,
                        sub30ZSEndTime=sub30ZSEndTime,
                        sub30ZSInfo=sub30ZSInfo,
                        sub15ZSStartTime=sub15ZSStartTime,
                        sub15ZSEndTime=sub15ZSEndTime,
                        sub15ZSInfo=sub15ZSInfo,
                        sub05ZSStartTime=sub05ZSStartTime,
                        sub05ZSEndTime=sub05ZSEndTime,
                        sub05ZSInfo=sub05ZSInfo,
                        )
    session.add(s1)
    session.commit()
    session.close()


def clean_candidate_stock():
    session = session_factory()
    session.query(CandidateStock).delete()
    session.commit()

def get_candidate_stock(code,candidateDate):
    session = session_factory()
    people_query = session.query(CandidateStock).filter(
        and_(CandidateStock.code == code,CandidateStock.cadidateDate == candidateDate))
    session.close()
    return people_query.all()

def get_candidate_stock_list_by_date(candidateDate):
    session = session_factory()
    sql = "SELECT * FROM condidatestock2 WHERE cadidateDate= '"+ str(candidateDate) +"' group by code"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


if __name__ == "__main__":
    print('1111')
