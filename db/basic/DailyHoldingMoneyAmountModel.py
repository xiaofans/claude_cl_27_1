from datetime import date
from db.common.base import  *
from db.basic.DailyHoldingMoneyAmount import DailyHoldingMoneyAmount
from sqlalchemy import and_
def create_day_record(date,total,available):
    session = session_factory()
    s1 = DailyHoldingMoneyAmount(date=date,total=total,available=available)
    session.add(s1)
    session.commit()
    session.close()


def get_day_record(date):
    session = session_factory()
    people_query = session.query(DailyHoldingMoneyAmount).filter(DailyHoldingMoneyAmount.date == date)
    session.close()
    return people_query.all()



def delete_daily_money_amount_record(date):
    session = session_factory()
    session.query(DailyHoldingMoneyAmount).filter(and_(DailyHoldingMoneyAmount.date == date)).delete()
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031',10,2)
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(s)