from datetime import date
from db.common.base import  *
from db.basic.Task import Task
from sqlalchemy import and_
def create_task(year,month,date,freq,doneCount):
    session = session_factory()
    t1 = Task(year=year,date=date,month=month,freq=freq,doneCount=doneCount)
    session.add(t1)
    session.commit()
    session.close()


def get_tasks():
    session = session_factory()
    people_query = session.query(Task)
    session.close()
    return people_query.all()


def updateTask(taskId,freq,date,doneCount):
    session = session_factory()
    people_query = session.query(Task).filter(Task.id==taskId).update({'freq':freq,'date':date,'doneCount':doneCount})
    session.commit()
    session.close()
    #print(people_query)


def delete_stock(code,date):
    session = session_factory()
    session.delete(Task)
    session.commit()


if __name__ == "__main__":
    #updateTask(2,'60min','2021-01-06',90)
    #create_task(2021,1,'2021-01-01','15min',0)
    pass