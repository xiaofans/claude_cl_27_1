# -*- coding: utf-8 -*-
"""核心领域模型与处理组件。"""
from .enums import Direction, FractalType, MergeAction, Inclusion, FractalStrength, StrokeMode
from .bar import RawBar, MergedBar, make_raw_bar, inclusion_of
from .stage import Stage
from .move import Move
from .merger import KLineMerger, MergeEvent, merge_bars
from .fractal import Fractal, FractalDetector, classify, find_fractals, pattern_name, PATTERNS
from .stroke import (Stroke, StrokeBuilder, StrokeEvent, StrokeUpdate, StrokeStatus, StrokeAction, IgnoreReason,
                     UndoNote, StrokeRule, OldStrokeRule, NewStrokeRule, make_rule, build_strokes)
from .stroke_state import (StrokeState, StateTracker, StateTransition, UP_EXTENDING, UP_TOPPING, DOWN_EXTENDING,
                           DOWN_BOTTOMING, ALL_STATES, NEXT as STATE_NEXT, allowed as state_allowed)
from .segment import (Segment, SegmentBuilder, SegmentEvent, SegmentUpdate, SegmentView, SegmentStatus, SegmentEnd,
                      EndCase, FeatureElement, FeatureView, check_end, explain_end, feature_view, std_end,
                      build_segments)
from .pivot import (Pivot, PivotDetector, PivotEvent, PivotUpdate, PivotView, PivotStatus, PivotRelation, PivotSpec,
                    ThirdPoint, scan_pivots, find_pivots, relation_of, level_label)
from .macd import MacdCalculator, MacdPoint, Force, macd_of, AUTO_PERIOD, period_for
from .trend import (TrendType, TrendTypeBuilder, TrendKind, TrendStatus, TrendEvent, TrendUpdate, TrendView,
                    PivotGroup, UnitSpec, GroupSpec, OrientedPivot, NOTE_LABEL, decompose, find_trend_types,
                    LevelMove, Level, level_moves, recursive_levels, next_level, LADDER)
from .divergence import (DivergenceTracker, DivergenceRecord, DivergenceEvent, DivergenceUpdate, Comparison, Leave,
                         Leg, DivKind, DivState, DivOutcome, OUTCOME_TEXT, LAYER_LABEL, assess_pivot, assess_pair,
                         entering_leg, leaving_leg, nest, current_leave, compare_legs, records_of, event_for)
from .bsp import (BSPTracker, BSPoint, BSPEvent, BSPUpdate, BSKind, BSStatus, OUTCOME_LABEL as BSP_OUTCOME_LABEL,
                  REASON_LABEL as BSP_REASON_LABEL, POSITION_LABEL as BSP_POSITION_LABEL)
from .same_level import (SameLevelTracker, SLUnit, SLSpec, SLPivot, SLReason, SLStatus, SLEvent, SLUpdate,
                         SLUnitView, scan_unit, pivot_at, compare_moves, same_level_units)
from .same_level import decompose as same_level_decompose
from .multilevel import (StateMatrix, MatrixChange, PairDiag, diagnose, TurnCheck, turn_checks, Episode, StrokeLife,
                         sweep_pair, NestNode, CrossNest, live_chain, match_record, PointLink, link_points, ChainNode,
                         point_chain, SmallToLarge, small_to_large, STAGE_LABEL, GRADE_UP, GRADE_DOWN)

__all__ = [
    'Direction', 'FractalType', 'MergeAction', 'Inclusion', 'FractalStrength', 'StrokeMode',
    'RawBar', 'MergedBar', 'make_raw_bar', 'inclusion_of',
    'Stage', 'Move', 'KLineMerger', 'MergeEvent', 'merge_bars',
    'Fractal', 'FractalDetector', 'classify', 'find_fractals', 'pattern_name', 'PATTERNS',
    'Stroke', 'StrokeBuilder', 'StrokeEvent', 'StrokeUpdate', 'StrokeStatus', 'StrokeAction', 'IgnoreReason',
    'UndoNote', 'StrokeRule', 'OldStrokeRule', 'NewStrokeRule', 'make_rule', 'build_strokes',
    'StrokeState', 'StateTracker', 'StateTransition', 'UP_EXTENDING', 'UP_TOPPING', 'DOWN_EXTENDING',
    'DOWN_BOTTOMING', 'ALL_STATES', 'STATE_NEXT', 'state_allowed',
    'Segment', 'SegmentBuilder', 'SegmentEvent', 'SegmentUpdate', 'SegmentView', 'SegmentStatus', 'SegmentEnd',
    'EndCase', 'FeatureElement', 'FeatureView', 'check_end', 'explain_end', 'feature_view', 'std_end', 'build_segments',
    'Pivot', 'PivotDetector', 'PivotEvent', 'PivotUpdate', 'PivotView', 'PivotStatus', 'PivotRelation', 'PivotSpec',
    'ThirdPoint', 'scan_pivots', 'find_pivots', 'relation_of', 'level_label',
    'MacdCalculator', 'MacdPoint', 'Force', 'macd_of', 'AUTO_PERIOD', 'period_for',
    'TrendType', 'TrendTypeBuilder', 'TrendKind', 'TrendStatus', 'TrendEvent', 'TrendUpdate', 'TrendView',
    'PivotGroup', 'UnitSpec', 'GroupSpec', 'OrientedPivot', 'NOTE_LABEL', 'decompose', 'find_trend_types',
    'LevelMove', 'Level', 'level_moves', 'recursive_levels', 'next_level', 'LADDER',
    'DivergenceTracker', 'DivergenceRecord', 'DivergenceEvent', 'DivergenceUpdate', 'Comparison', 'Leave', 'Leg',
    'DivKind', 'DivState', 'DivOutcome', 'OUTCOME_TEXT', 'LAYER_LABEL', 'assess_pivot', 'assess_pair',
    'entering_leg', 'leaving_leg', 'nest', 'current_leave', 'compare_legs', 'records_of', 'event_for',
    'BSPTracker', 'BSPoint', 'BSPEvent', 'BSPUpdate', 'BSKind', 'BSStatus', 'BSP_OUTCOME_LABEL', 'BSP_REASON_LABEL',
    'BSP_POSITION_LABEL',
    'StateMatrix', 'MatrixChange', 'PairDiag', 'diagnose', 'TurnCheck', 'turn_checks', 'Episode', 'StrokeLife',
    'sweep_pair', 'NestNode', 'CrossNest', 'live_chain', 'match_record', 'PointLink', 'link_points', 'ChainNode',
    'point_chain', 'SmallToLarge', 'small_to_large', 'STAGE_LABEL', 'GRADE_UP', 'GRADE_DOWN',
    'SameLevelTracker', 'SLUnit', 'SLSpec', 'SLPivot', 'SLReason', 'SLStatus', 'SLEvent', 'SLUpdate', 'SLUnitView',
    'scan_unit', 'pivot_at', 'compare_moves', 'same_level_units', 'same_level_decompose',
]
