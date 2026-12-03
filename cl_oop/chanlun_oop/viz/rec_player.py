# -*- coding: utf-8 -*-
"""
Step 9 回放页的数据（DATA.rc）：从 1 分钟线段递归出各级别，按 1 分钟K线逐根重放；同一遍顺带 Step 11 的数据（DATA.sl：
5 分钟级别的同级别分解）。

    rep = RecursiveReplay(df_1min, depth=4, symbol='300308.SZ')
    data = rep.build()        # {'rc': ..., 'sl': ...}，放进回放页（AlgorithmPlayer 的 rc_data / sl_data）

一步 = 某根 1 分钟K线上，第 2 级以上的结构有了一次"大"变化：次级别走势出现、结束、被撤掉、确认；中枢成立、离开、出现第三类
买卖点、结束、9 段；走势类型出现、改变种类；买卖点成立；当下的区间套变了。只有一张图（1 分钟K线），各级的次级别走势、
中枢都画在同一根横轴上（序号都是 1 分钟K线的），K线按 5 根一组画（只是画法，结构都在 1 分钟K线上算）。
"""
from typing import Dict, List, Optional

from ..core.multilevel import STATE_WORD
from ..core.pivot import PivotStatus
from ..core.segment import SegmentStatus
from ..data.base import normalize_frame
from ..recursive import RecursiveAnalyzer
from .ml_player import LevelSnapshot
from .player import QUOTES, _cmp_row, _common, _sl_action, _sl_quotes, _sl_row

_MV = {'open': 'o', 'ended': 'e', 'confirmed': 'c', SegmentStatus.OPEN: 'o', SegmentStatus.ENDED: 'e',
       SegmentStatus.CONFIRMED: 'c'}
_PV = {PivotStatus.CONFIRMED: 'c', PivotStatus.ENDED: 'e', PivotStatus.EXTENDING: 'x'}

ACTION_LABEL = {'start': '回放起点', 'move': '次级别走势出现', 'mend': '次级别走势结束', 'mrm': '次级别走势被撤掉',
                'mconf': '次级别走势确认', 'pform': '中枢成立', 'pleave': '离开中枢', 'third': '第三类买卖点',
                'pend': '中枢结束', 'prm': '中枢被撤掉', 'pup': '9 段：构成上一级的中枢', 'tform': '走势类型出现',
                'tkind': '走势类型改变种类', 'bsp': '买卖点成立', 'nest': '区间套变了'}
ACTION_QUOTES = {'move': ['L35-4', 'L35-5'], 'mend': ['L35-4'], 'mrm': ['L65-9'], 'mconf': ['0711-7'],
                 'pform': ['L35-4', 'L17-11'], 'pleave': ['L20-9'], 'third': ['L20-9', 'L61-9'], 'pend': ['L18-22'],
                 'prm': ['L65-9'], 'pup': ['L33-2', '0731-7'], 'tform': ['L17-7', 'L35-5'], 'tkind': ['L18-7'],
                 'bsp': ['L35-13', 'L53-7'], 'nest': ['L27-5', 'L61-7'], 'start': ['L63-5full', 'L35-4', '0711-7']}
PRIORITY = ('pup', 'third', 'pform', 'pleave', 'pend', 'prm', 'tkind', 'tform', 'bsp', 'move', 'mend', 'mrm', 'mconf')
SPLIT_QUOTES = ['L33-2', 'L54-19', '0731-7', 'L20-5']


def _r4(x: float) -> float:
    return float('%.4g' % x)


def _short(t) -> str:
    s = str(t)
    return s[5:16] if len(s) >= 16 else s


class RecursiveReplay:
    """df：1 分钟K线表；depth：递归几级；window：(起, 止) 1 分钟K线序号（默认全部）；sl_level：Step 11 用哪一级
    （同级别分解，默认 5 分钟级别；'' 不要）；fine：画K线时几根并成一根。"""

    def __init__(self, df, depth: int = 4, config=None, symbol: str = '', name: str = '', window=None,
                 sl_level: str = '5分钟', fine: int = 5):
        from dataclasses import replace
        from ..config import ChanConfig
        self.df = normalize_frame(df)
        self.symbol, self.name = symbol, name
        cfg = config if config is not None else ChanConfig()
        configs = {sl_level: replace(cfg, same_level=True)} if sl_level else None
        self.ra = RecursiveAnalyzer(cfg, symbol, depth, configs=configs)
        self.sl_level = sl_level if sl_level in self.ra else ''
        n = len(self.df)
        self.window = (max(0, window[0]), min(window[1], n - 1)) if window else (0, n - 1)
        self.fine = max(1, fine)
        self.steps = []                 # type: List[dict]
        self.sl_steps = []              # type: List[dict]

    # ------------------------------------------------------------------ 一遍
    def _rows(self, snap: LevelSnapshot, li: int):
        an = self.ra[self.ra.freqs[li]]
        mv = [[m.start.raw_index, m.start.price, m.end.raw_index, m.end.price, _MV[m.status],
               int(getattr(m, 'split', False)), int(getattr(m, 'sub', False))] for m in an.segments]
        pv = [snap.pivot(li, p) + [int(p.upgraded)] for p in an.pivots]
        return mv, pv

    def _major(self, up) -> list:
        """这根K线上第 2 级以上的大变化：[(级别序号, 代码, 说明)]。"""
        out = []
        F = self.ra.freqs
        for li, name in enumerate(F):
            r = up.results[name]
            if li == 0:
                continue
            mv, pv, tr, bp = r.segment, r.pivot, r.trend, r.bsp
            if mv is not None and mv.changes:
                for code, items in (('move', mv.formed), ('mend', mv.ended), ('mrm', mv.removed), ('mconf', mv.confirmed)):
                    if items:
                        out.append((li, code, mv.text))
                        break
            if pv is not None and pv.changes:
                thirds = [v for v in pv.third if v.third is not None and v.third.status != 'candidate']   # 候选不算
                for code, items in (('pup', pv.upgraded), ('third', thirds), ('pform', pv.formed), ('pleave', pv.left),
                                    ('pend', pv.ended), ('prm', pv.removed)):
                    if items:
                        out.append((li, code, pv.text))
                        break
            if tr is not None and tr.changes:
                if tr.formed:
                    out.append((li, 'tform', tr.text))
                elif tr.changed:
                    out.append((li, 'tkind', tr.text))
            if bp is not None and bp.changes:
                est = [p for p, o, nw in bp.changed if nw.value in ('ended', 'confirmed') and o.value == 'candidate']
                if est:
                    out.append((li, 'bsp', bp.text))
        return out

    def build(self) -> Dict[str, Optional[dict]]:
        ra, F = self.ra, self.ra.freqs
        nL = len(F)
        w0, w1 = self.window
        snap = LevelSnapshot(ra, F, [0] * nL)
        prev_mv, prev_pv = [[] for _ in F], [[] for _ in F]
        prev_ns, prev_sig = None, None
        sl_prev = ([], [])
        sl = ra[self.sl_level] if self.sl_level else None
        k = 0
        for up in ra.iter_feed(self.df):
            i = up.at
            if sl is not None and i >= w0:
                r = up.results[self.sl_level]
                if r.same_level is not None and r.same_level.changes:
                    sl_prev = self._sl_snapshot(sl, r, sl_prev)
            if i < w0 or i > w1:
                continue
            major = self._major(up)
            nest_changed = False
            if any(up.results[n].divergence is not None and up.results[n].divergence.changes for n in F) or k == 0:
                ch = ra.nest()
                sig = ch.signature
                if sig != prev_sig:
                    nest_changed = True
                    prev_sig = sig
                    prev_ns = (ch, snap.nest(ch))
            if not major and not nest_changed and k > 0:
                continue
            st = {'i': i, 't': _short(up.results[F[0]].raw.time)}
            mvd, pvd = [], []
            for li in range(nL):
                mv, pv = self._rows(snap, li)
                km, kp = _common(mv, prev_mv[li]), _common(pv, prev_pv[li])
                mvd.append([km, mv[km:]] if (km < len(mv) or len(mv) != len(prev_mv[li])) else None)
                pvd.append([kp, pv[kp:]] if (kp < len(pv) or len(pv) != len(prev_pv[li])) else None)
                prev_mv[li], prev_pv[li] = mv, pv
            st['mv'], st['pv'] = mvd, pvd
            if k == 0:
                code, li, text = 'start', nL - 1, ''
            elif major:
                li, code, text = max(major, key=lambda x: (x[0], -PRIORITY.index(x[1])))
            else:
                code, li, text = 'nest', 0, ''
            if nest_changed:
                st['ns'] = prev_ns[1]
            st['a'], st['lv'] = code, li
            parts = []
            for lj, c, tx in major:
                if tx:
                    parts.append('%s：%s' % (F[lj], tx))
            if nest_changed or code == 'start':
                parts.append(self._nest_text(prev_ns[0]))
            st['x'] = ''.join(p if p.endswith('。') else p + '。' for p in parts) if parts else '结构没有大的变化。'
            q = list(ACTION_QUOTES.get(code, []))
            if code in ('move', 'mend') and any(m.split for m in ra[F[li]].segments[-3:]):
                q += [x for x in SPLIT_QUOTES if x not in q]
            if nest_changed and code != 'nest':
                q += ['L27-5']
            if code == 'start':
                q += ['L63-6', 'L84-21']
            st['q'] = [x for x in q if x in QUOTES]
            self.steps.append(st)
            k += 1
        return {'rc': self._data(), 'sl': self._sl_data()}

    def _nest_text(self, ch) -> str:
        if ch is None or not ch.nodes:
            return '当下的区间套：最高一级当下没有离开中枢的走势。'
        txt = '当下的区间套（从 %s 起）：%s' % (ch.nodes[0].level, ch.text())
        n = 0
        for nd in ch.nodes:
            if not nd.is_candidate:
                break
            n += 1
        if n == 0:
            return txt + '；%s 这一层%s，还谈不上往下套（L27 第5段：先找到大级别的背驰段）' % (
                ch.nodes[0].level, STATE_WORD[ch.nodes[0].state])
        if n < len(ch.nodes):
            return txt + '；从 %s 往下连续 %d 级是背驰段' % (ch.nodes[0].level, n)
        return txt + '；各级的背驰段一层套一层，转折点就在最里面那一层的范围里（L27 第5段）'

    # ------------------------------------------------------------------ Step 11
    def _sl_snapshot(self, lv, r, prev):
        """5 分钟级别的同级别分解变了一次（格式同 AlgorithmPlayer._sl_snapshot，单位是次级别走势）。"""
        prev_sg, prev_ul = prev
        segs = lv.segments
        sg = [[g.start.raw_index, g.start.price, g.end.raw_index, g.end.price, _MV[g.status], g.high, g.low]
              for g in segs]
        U = lv.same_level_units
        ul = [_sl_row(u, segs) for u in U]
        ev = r.same_level
        action, f, ghost = _sl_action(ev)
        u = U[f] if f is not None and f < len(U) else None
        ks, ku = _common(sg, prev_sg), _common(ul, prev_ul)
        cp = u.spec.cmp if u is not None else None
        self.sl_steps.append({
            'i': r.raw.index, 't': _short(r.raw.time), 'sg': [ks, sg[ks:]], 'ul': [ku, ul[ku:]],
            'a11': action, 'f11': f, 'o11': ghost, 's11': ev.explain(), 'n11': u.explain() if u is not None else '',
            'q11': _sl_quotes(action, u), 'cmp': _cmp_row(cp) if cp is not None else None,
        })
        return sg, ul

    def _sl_start(self) -> Optional[int]:
        S = self.sl_steps
        if not S:
            return None
        ul, over, end = [], None, None
        for j, st in enumerate(S):
            kp, tl = st['ul']
            ul = ul[:kp] + tl
            if st['a11'] == 'end':
                f = st['f11']
                if f is not None and f < len(ul) and ul[f][8] in ('u', 'd'):
                    return j
                end = j if end is None else end
            elif st['a11'] == 'over' and over is None:
                over = j
        return over if over is not None else (end or 0)

    def _sl_data(self) -> Optional[dict]:
        if not self.sl_level or not self.sl_steps:
            return None
        from ..core.same_level import SLReason
        lv = self.ra[self.sl_level]
        tr = lv.same_level_tracker
        U = tr.units
        done = [u for u in U if u.spec.end is not None]
        reasons = {}
        for u in done:
            reasons[u.reason.value] = reasons.get(u.reason.value, 0) + 1
        return {
            'meta': {'level': tr.level, 'units': len(done), 'trends': sum(1 for u in done if u.is_trend),
                     'minimal': sum(1 for u in done if u.segment_count == 3), 'segments': len(lv.segments),
                     'reasons': reasons, 'ends': sum(len(u.history) for u in U),
                     'revised': sum(len(u.history) - (1 if u.spec.end is not None else 0) for u in U),
                     'prefix': tr.prefix, 'labels': {x.value: x.label for x in SLReason}, 'start': self._sl_start(),
                     'rc': True, 'unit': '次级别走势', 'macd': lv.div_macd.label,
                     'li': list(self.ra.freqs).index(self.sl_level)},
            'steps': self.sl_steps,
        }

    # ------------------------------------------------------------------ 汇总
    def _start_step(self) -> int:
        """打开时停在哪一步：区间套最深的那一步，其次是最高一级第一次出现中枢。"""
        best, bj = -1, 0
        for j, st in enumerate(self.steps):
            ns = st.get('ns')
            if ns is not None and ns['d'] > best:
                best, bj = ns['d'], j
        if best >= 3:
            return bj
        top = len(self.ra.freqs) - 1
        for li in range(top, 0, -1):
            for j, st in enumerate(self.steps):
                if st['a'] == 'pform' and st['lv'] == li:
                    return j
        return bj

    def _data(self) -> dict:
        ra, F = self.ra, self.ra.freqs
        w0, w1 = self.window
        raws = ra.raw_bars[w0:w1 + 1]
        g = self.fine
        bars = []
        for k in range(0, len(raws), g):
            b = raws[k:k + g]
            bars.append([b[0].index, max(x.high for x in b), min(x.low for x in b), b[-1].index, _short(b[0].time)])
        macd = []
        for li, name in enumerate(F):
            if li == 0:
                macd.append(None)
                continue
            m = ra[name].div_macd
            rows = [[a, b, _r4(d), _r4(e), _r4(h)] for a, b, d, e, h in m.series() if b >= w0 and a <= w1]
            macd.append(rows)
        counts = []
        for name in F:
            an = ra[name]
            counts.append({'moves': len(an.segments), 'pivots': len(an.pivots),
                           'split': sum(1 for x in an.segments if getattr(x, 'split', False)),
                           'tt': len(an.trend_types), 'trends': sum(1 for t in an.trend_types if t.is_trend),
                           'bsps': sum(1 for p in an.bsps if p.was_ended), 'macd': an.div_macd.label})
        return {
            'meta': {'symbol': self.symbol, 'name': self.name, 'levels': list(F), 'start': w0, 'end': w1,
                     'from': str(raws[0].time)[:16], 'to': str(raws[-1].time)[:16], 'fine': g, 'n': len(ra.raw_bars),
                     'reached': ra.reached(), 'counts': counts, 'start_step': self._start_step(),
                     'labels': ACTION_LABEL, 'words': STATE_WORD,
                     'units': ['线段'] + ['%s走势' % F[li - 1] for li in range(1, len(F))]},
            'bars': bars,                  # [首根序号, 高, 低, 末根序号, 首根时间]
            'macd': macd,                  # 各级（第 2 级起）：[首根, 末根, DIF, DEA, 柱子]
            'steps': self.steps,
        }


def build_rc_data(df, depth: int = 4, config=None, symbol: str = '', name: str = '', window=None) -> dict:
    return RecursiveReplay(df, depth, config, symbol, name, window).build()
