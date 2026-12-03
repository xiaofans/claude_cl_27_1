import pandas as pd
from sqlalchemy import create_engine

df = pd.read_csv('E:/my_dev/mychanlun/clfree/testdata/0_000002.XSHE.csv')
print(df[df['open']==25.18]['low'].tolist())