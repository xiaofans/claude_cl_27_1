#https://www.cnblogs.com/gcgc/p/11594467.html

from hx_auto_2 import  *

if __name__ == '__main__':
    date = getCurrentDate()
    tickRun(date)
    generate_date_txt(date)
    downloadHangYeInfo(date)
