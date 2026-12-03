# -*- coding: utf-8 -*-
"""
一键核对分钟线前复权，屏幕输出同时写到 cl_verify/qfq_check_result.txt（要连 tushare，不写数据库）：
  1. --qfq 600036.SH 36：招商银行，和 tushare 官方 pro_bar(adj='qfq') 逐根对比 9.6 万根，列出除权除息日；
     再按 ESChartService4 现在的 page=36 分段取一遍，看各段是否用同一个复权基准（约 90 次请求）
  2. --qfq 001317.SZ：同样对比一遍（约 50 次请求）
"""
import os
import platform
import runpy
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'qfq_check_result.txt')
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
            for mod in ('numpy', 'pandas', 'tushare'):
                try:
                    m = __import__(mod)
                    print('  %s %s' % (mod, getattr(m, '__version__', '?')))
                except Exception as e:
                    print('  %s 导入失败：%r' % (mod, e))
            run(['--qfq', '600036.SH', '36'])
            run(['--qfq', '001317.SZ'])
            print('\n全部结束：%s' % time.strftime('%Y-%m-%d %H:%M:%S'))
        finally:
            sys.stdout = old
