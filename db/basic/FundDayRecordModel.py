from datetime import date
from db.common.base import  *
from db.basic.FundDayRecord import FundDayRecord
from sqlalchemy import and_,text
def create_day_record(code,date,type,subType,freq,weiInfo):
    session = session_factory()
    s1 = FundDayRecord(code=code,date=date,type=type,subType= subType,freq=freq,weiInfo=weiInfo,remark='')
    session.add(s1)
    session.commit()
    session.close()

def get_sell_stock_by_date(date,code):
    session = session_factory()
    sql = "select * from funddayrecord where date = '"+date+"' and type='sell' and code ='"+code+"'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_fen_lei_day_record(date,preDate,type):
    session = session_factory()
    sql = ""
    if type == 1:
        sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '" + date + "' and type='buy' and code not in (select code from dayrecord2 WHERE date ='" + preDate + "') GROUP BY code ORDER BY count DESC"
    else:
        sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '" + date + "' and type='buy' and code  in (select code from dayrecord2 WHERE date ='" + preDate + "') GROUP BY code ORDER BY count DESC"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_sorted_day_record(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='buy'  GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_sorted_day_record_sell(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='sell'  GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result



def get_sorted_day_record_31(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='buy' and subType='buy3'  GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_sorted_day_record_39(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='buy' and subType='buy3' GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_sorted_day_record_pre_date_ld3_buy3(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='buy' and subType='buy3'  GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_sorted_day_record_current_date_td3_buy3(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='buy' and subType='buy3'  GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_sorted_day_record_ld3(cDate):
    session = session_factory()
    sql = "SELECT code, count( * ) AS count FROM funddayrecord WHERE date = '"+ str(cDate) +"' and type='buy' and subType='buy3'  GROUP BY code ORDER BY count DESC"
    print('sql:',sql)
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_stock_sub_type(code,cDate):
    session = session_factory()
    sql = "SELECT subType FROM funddayrecord WHERE date = '" + str(cDate) + "' and code = '" + str(code) + "'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_stock_single_info(code,cDate):
    session = session_factory()
    sql = "SELECT * FROM funddayrecord WHERE date = '" + str(cDate) + "' and code = '" + str(code) + "' and type='buy' and subType in ('buy3','buy23') order by freq"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result

def get_stock_info(code,cDate):
    session = session_factory()
    sql = "SELECT * FROM funddayrecord WHERE date = '" + str(cDate) + "' and code = '" + str(code) + "'"
    query_b = text(sql)
    result = session.execute(query_b)
    session.close()
    return result


def get_day_record(date):
    session = session_factory()
    people_query = session.query(FundDayRecord).filter(FundDayRecord.date == date,FundDayRecord.type == 'buy')
    session.close()
    return people_query.all()


def get_day_record3(date,type):
    session = session_factory()
    people_query = session.query(FundDayRecord).filter(and_(FundDayRecord.type == type,FundDayRecord.date == date))
    session.close()
    return people_query.all()


def get_day_record2(date,type,subType):
    session = session_factory()
    people_query = session.query(FundDayRecord).filter(and_(FundDayRecord.type == type,FundDayRecord.subType == subType,FundDayRecord.date == date))
    session.close()
    return people_query.all()



def get_day_record_freq_subtype(date,type,subType,freq):
    session = session_factory()
    people_query = session.query(FundDayRecord).filter(and_(FundDayRecord.type == type,FundDayRecord.subType == subType,FundDayRecord.date == date,FundDayRecord.freq==freq))
    session.close()
    return people_query.all()


def get_sell_code_date(date):
    session = session_factory()
    people_query = session.query(FundDayRecord).filter(
        and_(FundDayRecord.date == date, FundDayRecord.type == 'sell'))
    session.close()
    return people_query.all()


def delete_stock(code,date):
    session = session_factory()
    session.delete(FundDayRecord)
    session.commit()


if __name__ == "__main__":
    stocks = get_day_record('2021-06-04')
    if len(stocks) == 0:
        create_day_record('600031','2021-06-04','sell','sell3')
    stocks = get_day_record('2021-06-04')

    for s in stocks:
        print(f'{s.date} ')
