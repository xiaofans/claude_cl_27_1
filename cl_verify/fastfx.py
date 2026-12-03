# 与 ts_hx_finder_c1_cdb2.make_fenxing 逐行等价的列表实现（只为提速，逻辑不改）
import pandas as pd

def make_fenxing_fast(code, date, dft, freq):
    low = list(dft['low']); high = list(dft['high'])
    op = list(dft['open']); cl = list(dft['close'])
    tt = list(dft['trade_time']); dtm = list(dft['datetime'])
    lab = list(dft.index)
    pos = {l: k for k, l in enumerate(lab)}
    i = 0
    while True:   # df['low'][i] 按标签取值
        if (low[pos[i]] <= low[pos[i + 1]]) or (high[pos[i]] <= high[pos[i + 1]]):
            i += 1
        else:
            break
    s = pos[i]
    L, H, O, C, T, D = low[s:], high[s:], op[s:], cl[s:], tt[s:], dtm[s:]
    while True:
        temp_len = len(L)
        i = 0
        while i <= len(L) - 4:
            if (L[i+2] >= L[i+1] and H[i+2] <= H[i+1]) or (L[i+2] <= L[i+1] and H[i+2] >= H[i+1]):
                if L[i+1] > L[i]:
                    L[i+2] = max(L[i+1], L[i+2]); H[i+2] = max(H[i+1], H[i+2])
                else:
                    L[i+2] = min(L[i+1], L[i+2]); H[i+2] = min(H[i+1], H[i+2])
                for arr in (L, H, O, C, T, D):
                    del arr[i+1]
                continue
            i += 1
        if len(L) == temp_len:
            break
    ul = [0]
    for i in range(len(L) - 2):
        if L[i+2] < L[i+1] and L[i] < L[i+1]:
            ul.append(1); continue
        if L[i+2] > L[i+1] and L[i] > L[i+1]:
            ul.append(-1); continue
        ul.append(0)
    ul.append(0)
    n = len(L)
    i = 0
    while ul[i] == 0 and i < n - 2:
        i += 1
    a = i
    i = 0
    while (sum(abs(x) for x in ul[a+i+1:a+i+4]) > 0 or ul[a+i] == 0) and i < (n - a) - 2:
        i += 1
    b = a + i
    df1 = pd.DataFrame({'low': L[b:], 'high': H[b:], 'od': ul[b:], 'datetime': D[b:],
                        'trade_time': T[b:], 'open': O[b:], 'close': C[b:]},
                       index=range(b, n))
    return df1
