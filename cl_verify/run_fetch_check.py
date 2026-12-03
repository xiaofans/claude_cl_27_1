# -*- coding: utf-8 -*-
"""
一键运行 es4_fast_verify.py 的三项检查，屏幕输出同时写到 cl_verify/fetch_check_result.txt：
  1. --fetch 001317.SZ 20：连 tushare 核对 page>12 分段取数（约 35 次请求）
  2. 001317.SZ 最近 3 万根：加速版引擎与原版逐位对比（不连网、不写库）
  3. --chart 001317.SZ：离线跑一遍新版 ESChartService4，看本机耗时
"""
import os
import platform
import runpy
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'fetch_check_result.txt')
VERIFY = os.path.join(HERE, 'es4_fast_verify.py')


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
            st.flush()

    def flush(self):
        for st in self.streams:
            st.flush()


def run(args):
    print('\n==== python es4_fast_verify.py %s ====' % ' '.join(args))
    t0 = time.time()
    sys.argv = [VERIFY] + args
    try:
        runpy.run_path(VERIFY, run_name='__main__')
    except SystemExit:
        pass
    except BaseException:
        traceback.print_exc(file=sys.stdout)
    print('（用时 %.1fs）' % (time.time() - t0))


if __name__ == '__main__':
    with open(LOG, 'w', encoding='utf-8') as f:
        old = sys.stdout
        sys.stdout = Tee(old, f)
        try:
            print('开始：%s  Python %s  %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), platform.python_version(), sys.executable))
            for mod in ('numpy', 'pandas', 'pyecharts', 'simplejson', 'tushare'):
                try:
                    m = __import__(mod)
                    print('  %s %s' % (mod, getattr(m, '__version__', '?')))
                except Exception as e:
                    print('  %s 导入失败：%r' % (mod, e))
            run(['--fetch', '001317.SZ', '20'])
            run(['001317.SZ'])
            run(['--chart', '001317.SZ'])
            print('\n全部结束：%s' % time.strftime('%Y-%m-%d %H:%M:%S'))
        finally:
            sys.stdout = old
