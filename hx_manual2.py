from hx_auto import  *



def getCurrentDate():
    cDate = time.strftime('%Y-%m-%d')
    #print(cDate)
    return cDate

if __name__ == '__main__':
    date = input('请输入日期')
    pushStocks2(date)