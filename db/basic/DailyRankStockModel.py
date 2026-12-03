from datetime import date
from db.common.base import  *
from db.basic.DailyRankStock import DailyRankStock
from sqlalchemy import and_
def create_day_record(code,date,rank,freq,type):
    session = session_factory()
    s1 = DailyRankStock(code=code,date=date,rank=rank,freq=freq,type=type)
    session.add(s1)
    session.commit()
    session.close()


def get_rank_record(date,freq,type):
    session = session_factory()
    people_query = session.query(DailyRankStock).filter(DailyRankStock.date == date,DailyRankStock.freq == freq,DailyRankStock.type == type)
    session.close()
    return people_query.all()
def get_day_record(date):
    session = session_factory()
    people_query = session.query(DailyRankStock).filter(DailyRankStock.date == date)
    session.close()
    return people_query.all()

def get_day_record2(date,rank):
    session = session_factory()
    people_query = session.query(DailyRankStock).filter(and_(DailyRankStock.rank == rank,DailyRankStock.date == date))
    session.close()
    return people_query.all()


def get_stock_record_info(code):
    session = session_factory()
    people_query = session.query(DailyRankStock).filter(and_(DailyRankStock.code == code))
    session.close()
    return people_query.all()


def delete_rank_date_stock(date):
    session = session_factory()
    session.query(DailyRankStock).filter(and_(DailyRankStock.date == date)).delete()
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031','2021-06-04',1)
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(f'{s.date} ')
