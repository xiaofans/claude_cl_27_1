from pywencai import Wencai

def wencai_query(query_string):
    wc = Wencai(query_string)
    data = wc.result
    return data

# 示例查询: “上市不满1年的股票”
query_result = wencai_query("上市不满1年的股票")
print(query_result)
