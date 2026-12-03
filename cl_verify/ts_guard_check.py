# -*- coding: utf-8 -*-
"""
在你的电脑上核对 es_chart_fast 的 tushare 请求保护（不发任何 tushare 请求，不写数据库），结果同时写到
cl_verify/ts_guard_check_result.txt：

  1. token 文件：9 个进程同时反复 TSDataSource()（会 ts.set_token 重写 ~/tk.csv）再 ts.pro_api()（读 tk.csv），
     先不装保护，看会不会读到空文件（就是 hx_quick_daily_run_timer_v5 里的 EmptyDataError），再装上保护看一遍；
  2. 限频：9 个进程同时抢着发“请求”（只走排队，不连网），把上限临时调到每分钟 6000 次，
     看本机合计是否不超过上限、Windows 上的文件锁是否正常。
"""
import io
import contextlib
import multiprocessing as mp
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
LOG = os.path.join(HERE, 'ts_guard_check_result.txt')


def token_worker(n, guard):
    with contextlib.redirect_stdout(io.StringIO()):
        if guard:
            import es_chart_fast  # noqa: F401  import 时装好保护
        import tushare as ts
        from ts_data_source import TSDataSource
    kinds = {}
    for _ in range(n):
        try:
            TSDataSource()           # 里面 ts.set_token(...) 重写 ~/tk.csv
            ts.pro_api()             # pro_bar 每次都这样读 ~/tk.csv 拿 token
        except Exception as e:
            kinds[type(e).__name__] = kinds.get(type(e).__name__, 0) + 1
    return kinds


def throttle_worker(n, cap):
    with contextlib.redirect_stdout(io.StringIO()):
        import es_chart_fast as E
    E.TS_MAX_CALLS_PER_MIN = cap
    out = []
    for _ in range(n):
        E._throttle()
        out.append(time.time())
    return out


def max_in_window(ts_, w):
    best, j = 0, 0
    for i in range(len(ts_)):
        while ts_[i] - ts_[j] >= w:
            j += 1
        best = max(best, i - j + 1)
    return best


def main():
    ok = True
    print('开始：%s  %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), sys.executable))
    print('\n1. token 文件：9 个进程 × 200 次 TSDataSource() + ts.pro_api()')
    for guard in (False, True):
        with mp.Pool(9) as p:
            res = [p.apply_async(token_worker, (200, guard)) for _ in range(9)]
            res = [r.get(timeout=600) for r in res]
        kinds = {}
        for r in res:
            for k, v in r.items():
                kinds[k] = kinds.get(k, 0) + v
        print('   %s：出错 %d 次 %s' % ('装保护后' if guard else '不装保护', sum(kinds.values()), kinds or ''))
        if guard:
            ok &= not kinds
    print('\n2. 限频：9 个进程 × 50 次，上限临时调成每分钟 6000 次（相邻至少 0.01 秒）')
    t0 = time.time()
    with mp.Pool(9) as p:
        res = [p.apply_async(throttle_worker, (50, 6000)) for _ in range(9)]
        res = [r.get(timeout=600) for r in res]
    ts_ = sorted(t for r in res for t in r)
    span = ts_[-1] - ts_[0]
    w1 = max_in_window(ts_, 1.0)
    gaps = [b - a for a, b in zip(ts_, ts_[1:])]
    good = len(ts_) == 450 and w1 <= 102 and span >= 449 * 0.01 * 0.97
    print('   450 次用了 %.2f 秒（每分钟 %.0f 次），任意 1 秒内最多 %d 次（上限 101），相邻最小间隔 %.4f 秒：%s'
          % (span, len(ts_) / span * 60, w1, min(gaps), '正常' if good else '不正常'))
    ok &= good
    print('\n%s' % ('保护正常' if ok else '有问题，请把上面的输出发给我'))


class Tee:
    def __init__(self, *s):
        self.s = s

    def write(self, x):
        for st in self.s:
            st.write(x)
            st.flush()

    def flush(self):
        for st in self.s:
            st.flush()


if __name__ == '__main__':
    with open(LOG, 'w', encoding='utf-8') as f:
        old = sys.stdout
        sys.stdout = Tee(old, f)
        try:
            main()
        finally:
            sys.stdout = old
