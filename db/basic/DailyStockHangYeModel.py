from datetime import date
from db.common.base import  *
from db.basic.DailyStockHangYe import DailyStockHangYe
from sqlalchemy import and_,text
def create_day_record(code,date,hangyecode,hangyename):
    session = session_factory()
    s1 = DailyStockHangYe(code=code,date=date,hangyecode=hangyecode,hangyename=hangyename)
    session.add(s1)
    session.commit()
    session.close()


def get_hangye_max_stock(hangye_code,date):
    session = session_factory()
    sql = "select * from   (SELECT code, count( * ) AS count FROM dayrecord2 WHERE date = '"+date+"' and type='buy' GROUP BY code ORDER BY count DESC)  as a,(select code from dailystockhangye where hangyecode = '"+hangye_code+"' and date = '"+date+"') as b  WHERE a.code = b.code;"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_sort_hangye_day_reocrd(date):
    session = session_factory()
    sql = "SELECT hangyecode,hangyename, count( * ) AS count FROM dailystockhangye WHERE date = '" + date + "'  GROUP BY hangyecode ORDER BY count DESC"
    print('sql:', sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_day_record(date):
    session = session_factory()
    people_query = session.query(DailyStockHangYe).filter(DailyStockHangYe.date == date)
    session.close()
    return people_query.all()

def get_day_record2(date,hangyecode):
    session = session_factory()
    people_query = session.query(DailyStockHangYe).filter(and_(DailyStockHangYe.hangyecode == hangyecode,DailyStockHangYe.date == date))
    session.close()
    return people_query.all()

def get_day_record3(date,code):
    session = session_factory()
    people_query = session.query(DailyStockHangYe).filter(and_(DailyStockHangYe.code == code,DailyStockHangYe.date == date))
    session.close()
    return people_query.all()

def delete_hangye_code_date(date):
    session = session_factory()
    session.query(DailyStockHangYe).filter(
        and_(DailyStockHangYe.date == date)).delete()
    session.commit()

def get_stock_record_info(code):
    session = session_factory()
    people_query = session.query(DailyStockHangYe).filter(and_(DailyStockHangYe.code == code))
    session.close()
    return people_query.all()


def delete_rank_date_stock(date):
    session = session_factory()
    session.query(DailyStockHangYe).filter(and_(DailyStockHangYe.date == date)).delete()
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031','2021-06-04',1)
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(f'{s.date} ')
