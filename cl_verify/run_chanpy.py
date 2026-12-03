# -*- coding: utf-8 -*-
"""用开源 chan.py（github.com/Vespa314/chan.py）跑同一份 1 分钟数据，导出 笔 / 线段 / 线段的线段，作为独立参照。
需要先 git clone chan.py，并用环境变量 CHANPY_PATH 或 cl_validate.py --chanpy 指定其目录。"""
import os
import sys
import time
import pickle

import pandas as pd

CHAN = os.environ.get('CHANPY_PATH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chan.py')
sys.path.insert(0, os.path.abspath(CHAN))

from Chan import CChan                      # noqa: E402
from ChanConfig import CChanConfig          # noqa: E402
from Common.CEnum import KL_TYPE, DATA_FIELD, SEG_TYPE  # noqa: E402
from Common.CTime import CTime              # noqa: E402
from KLine.KLine_Unit import CKLine_Unit    # noqa: E402


def klus_from_df(df):
    out = []
    for i, r in enumerate(df.itertuples(index=False)):
        t = r.trade_time
        ct = CTime(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16]))
        k = CKLine_Unit({DATA_FIELD.FIELD_TIME: ct, DATA_FIELD.FIELD_OPEN: float(r.open),
                         DATA_FIELD.FIELD_HIGH: float(r.high), DATA_FIELD.FIELD_LOW: float(r.low),
                         DATA_FIELD.FIELD_CLOSE: float(r.close)})
        k.set_idx(i)
        out.append(k)
    return out


def run(df, conf=None):
    cfg = {"bi_strict": True, "bi_end_is_peak": True, "seg_algo": "chan", "zs_combine": False,
           "kl_data_check": False, "print_warning": False, "trigger_step": True}
    if conf:
        cfg.update(conf)
    chan = CChan(code='X', data_src='custom:none.none', lv_list=[KL_TYPE.K_1M], config=CChanConfig(cfg))
    chan.conf.trigger_step = False   # 构造时跳过自带数据源加载；之后一次性喂入、整体计算
    chan.do_init()
    chan.trigger_load({KL_TYPE.K_1M: klus_from_df(df)})
    kl = chan[KL_TYPE.K_1M]

    def bi_pts(bl):
        res = []
        for b in bl:
            res.append(dict(s=b.get_begin_klu().idx, e=b.get_end_klu().idx,
                            sp=b.get_begin_val(), ep=b.get_end_val(), sure=b.is_sure))
        return res

    def seg_pts(sl):
        res = []
        for s in sl:
            res.append(dict(s=s.get_begin_klu().idx, e=s.get_end_klu().idx,
                            sp=s.get_begin_val(), ep=s.get_end_val(), sure=s.is_sure))
        return res

    out = dict(bi=bi_pts(kl.bi_list), seg=seg_pts(kl.seg_list), segseg=seg_pts(kl.segseg_list))
    # 第三层：对 segseg 再做一次线段
    try:
        from Seg.SegListChan import CSegListChan
        from Seg.linkage import cal_seg  # noqa
    except Exception:
        pass
    try:
        from KLine.KLine_List import cal_seg as _cal_seg, get_seglist_instance
        s3 = get_seglist_instance(seg_config=chan.conf.seg_conf, lv=SEG_TYPE.SEG)
        _cal_seg(kl.segseg_list, s3, -1)
        out['seg3'] = seg_pts(s3)
    except Exception as e:  # pragma: no cover
        out['seg3_err'] = repr(e)
    zs = []
    for z in kl.zs_list:
        zs.append(dict(s=z.begin.idx, e=z.end.idx, zg=z.high, zd=z.low))
    out['bi_zs'] = zs
    return out


def main():
    path = sys.argv[1]
    df = pd.read_csv(path)
    t0 = time.time()
    extra = {}
    for kv in sys.argv[3:]:
        k, v = kv.split('=')
        extra[k] = v
    r = run(df, extra)
    print('time %.1fs' % (time.time() - t0))
    for k in ('bi', 'seg', 'segseg', 'seg3'):
        if k in r:
            print(k, len(r[k]))
    if 'seg3_err' in r:
        print('seg3_err', r['seg3_err'])
    with open(sys.argv[2], 'wb') as f:
        pickle.dump(r, f)


if __name__ == '__main__':
    import threading
    sys.setrecursionlimit(1000000)
    threading.stack_size(512 * 1024 * 1024)
    th = threading.Thread(target=main)
    th.start()
    th.join()
