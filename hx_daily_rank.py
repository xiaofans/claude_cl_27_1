from ESTraderMasterSina7 import ESTraderMasterSina7

def filter_rank_data():
    dateArr = ['2022-07-31',
               '2022-08-01','2022-08-03','2022-08-03','2022-08-04','2022-08-05',
               '2022-08-08','2022-08-09','2022-08-10','2022-08-11','2022-08-12',
               '2022-08-15', '2022-08-16', '2022-08-17', '2022-08-18', '2022-08-19',
               ]
    dateArr=['2022-08-02']
    es7 = ESTraderMasterSina7(False)
    for date in dateArr:
        es7.rank_stock_to_db(date,'5min','s1')
        es7.rank_stock_to_db(date, '5min', 's2')
        es7.rank_stock_to_db(date, '15min', 's2')

if __name__ == "__main__":
    filter_rank_data()