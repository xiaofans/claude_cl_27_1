# -*- coding: utf-8 -*-
"""
chanlun_oop —— 面向对象的缠论实现（依据《教你炒股票》108 课，逐步构建）。

    from chanlun_oop import ChanAnalyzer, ChanConfig
    from chanlun_oop.data import LocalCsvSource, Resampler

    df = LocalCsvSource().get_bars('002440.SZ', '30min')
    an = ChanAnalyzer.from_dataframe(df, symbol='002440.SZ', freq='30min')
    an.merged_bars, an.fractals, an.strokes, an.stroke_state, an.segments, an.pivots
    an.trend_types, an.pivot_groups, an.decomposition(), an.levels()
    an.divergences, an.divergence, an.bsps, an.live_bsps

    from chanlun_oop import RecursiveAnalyzer                  # Step 9：只在 1 分钟上画线段，往上递归出各级别
    ra = RecursiveAnalyzer.from_dataframe(LocalCsvSource().get_bars('300308.SZ', '1min'), depth=4, symbol='300308.SZ')
    ra['5分钟'].segments, ra['5分钟'].pivots, ra['5分钟'].bsps, ra.nest(), ra.describe_now()

    from chanlun_oop import MultiLevelAnalyzer                 # 对照：多周期联立（每个周期一个 ChanAnalyzer）

进度：Step 1 包含处理、Step 2 分型、Step 3 笔、Step 4 线段、Step 5 中枢、Step 6 走势类型、Step 7 背驰、Step 8 买卖点、
Step 9 级别递归与区间套、Step 10 回测（chanlun_oop.backtest）、Step 11 同级别分解。
架构与路线图见 docs/01_面向对象架构设计.md。
"""
__version__ = '0.11.0'

from .config import ChanConfig
from .core import (Direction, FractalType, MergeAction, Inclusion, FractalStrength, StrokeMode,
                   RawBar, MergedBar, make_raw_bar, Move, KLineMerger, MergeEvent, merge_bars,
                   Fractal, FractalDetector, find_fractals,
                   Stroke, StrokeBuilder, StrokeEvent, StrokeStatus, StrokeAction, IgnoreReason, UndoNote,
                   OldStrokeRule, NewStrokeRule, build_strokes, StrokeState,
                   Segment, SegmentBuilder, SegmentEvent, SegmentView, SegmentStatus, SegmentEnd, EndCase,
                   FeatureElement, build_segments,
                   Pivot, PivotDetector, PivotEvent, PivotView, PivotStatus, PivotRelation, ThirdPoint, find_pivots,
                   MacdCalculator, MacdPoint, Force, macd_of,
                   TrendType, TrendTypeBuilder, TrendKind, TrendStatus, TrendEvent, TrendView, PivotGroup,
                   OrientedPivot, find_trend_types, LevelMove, Level, level_moves, recursive_levels,
                   DivergenceTracker, DivergenceRecord, DivergenceEvent, Comparison, Leave, Leg, DivKind, DivState,
                   DivOutcome, BSPTracker, BSPoint, BSPEvent, BSKind, BSStatus,
                   StateMatrix, MatrixChange, PairDiag, CrossNest, NestNode, ChainNode, PointLink, diagnose)
from .analyzer import ChanAnalyzer, UpdateResult
from .multilevel import MultiLevelAnalyzer, MultiUpdate
from .recursive import RecursiveAnalyzer, RecLevel, RecUpdate

__all__ = [
    'ChanConfig', 'ChanAnalyzer', 'UpdateResult', 'MultiLevelAnalyzer', 'MultiUpdate',
    'RecursiveAnalyzer', 'RecLevel', 'RecUpdate',
    'Direction', 'FractalType', 'MergeAction', 'Inclusion', 'FractalStrength', 'StrokeMode',
    'RawBar', 'MergedBar', 'make_raw_bar', 'Move', 'KLineMerger', 'MergeEvent', 'merge_bars',
    'Fractal', 'FractalDetector', 'find_fractals',
    'Stroke', 'StrokeBuilder', 'StrokeEvent', 'StrokeStatus', 'StrokeAction', 'IgnoreReason', 'UndoNote',
    'OldStrokeRule', 'NewStrokeRule', 'build_strokes', 'StrokeState',
    'Segment', 'SegmentBuilder', 'SegmentEvent', 'SegmentView', 'SegmentStatus', 'SegmentEnd', 'EndCase',
    'FeatureElement', 'build_segments',
    'Pivot', 'PivotDetector', 'PivotEvent', 'PivotView', 'PivotStatus', 'PivotRelation', 'ThirdPoint', 'find_pivots',
    'MacdCalculator', 'MacdPoint', 'Force', 'macd_of',
    'TrendType', 'TrendTypeBuilder', 'TrendKind', 'TrendStatus', 'TrendEvent', 'TrendView', 'PivotGroup',
    'OrientedPivot', 'find_trend_types', 'LevelMove', 'Level', 'level_moves', 'recursive_levels',
    'DivergenceTracker', 'DivergenceRecord', 'DivergenceEvent', 'Comparison', 'Leave', 'Leg', 'DivKind', 'DivState',
    'DivOutcome', 'BSPTracker', 'BSPoint', 'BSPEvent', 'BSKind', 'BSStatus',
    'StateMatrix', 'MatrixChange', 'PairDiag', 'CrossNest', 'NestNode', 'ChainNode', 'PointLink', 'diagnose',
]
