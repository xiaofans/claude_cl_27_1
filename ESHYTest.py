import akshare as ak

# 东财源分钟K线（1/5/15/30/60 分钟），含当前最新一分钟
# 新浪源分钟K线（symbol 要带交易所前缀）
df2 = ak.stock_zh_a_minute(symbol="sh600000", period="1", adjust="")
print(df2)