from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker

#https://www.cnblogs.com/blueberry-mint/p/14277882.html  使用教程
engine = create_engine('mysql+mysqlconnector://root:8162516yu@localhost:3306/stock_master')
#engine = create_engine('mysql+mysqlconnector://root:8162516yu@123.57.84.73:3306/stock_master',pool_recycle=1800)
# use session_factory() to get a new Session
_SessionFactory = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine,expire_on_commit=False))

Base = declarative_base()


def session_factory():
    Base.metadata.create_all(engine)
    return _SessionFactory()
