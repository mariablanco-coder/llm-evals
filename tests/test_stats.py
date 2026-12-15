"""Tests de la capa estadistica — Wilson interval y MeanCI."""

from __future__ import annotations

import pytest

from llm_evals.core.stats import MeanCI, WilsonInterval


class TestWilsonInterval:
    def test_basic_shape(self):
        ci = WilsonInterval.compute(successes=47, trials=50, confidence=0.95)
        assert ci.point == pytest.approx(0.94)
        assert 0.0 < ci.lower < ci.point < ci.upper < 1.0

    def test_edge_zero_successes(self):
        ci = WilsonInterval.compute(successes=0, trials=30, confidence=0.95)
        assert ci.point == 0.0
        assert ci.lower == 0.0
        assert ci.upper > 0.0

    def test_edge_all_successes(self):
        ci = WilsonInterval.compute(successes=30, trials=30, confidence=0.95)
        assert ci.point == 1.0
        assert ci.upper == 1.0
        assert ci.lower < 1.0

    def test_more_data_shrinks_interval(self):
        small = WilsonInterval.compute(9, 10)
        large = WilsonInterval.compute(90, 100)
        assert (large.upper - large.lower) < (small.upper - small.lower)

    def test_higher_confidence_widens_interval(self):
        ci95 = WilsonInterval.compute(45, 50, 0.95)
        ci99 = WilsonInterval.compute(45, 50, 0.99)
        assert (ci99.upper - ci99.lower) > (ci95.upper - ci95.lower)

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            WilsonInterval.compute(-1, 10)
        with pytest.raises(ValueError):
            WilsonInterval.compute(11, 10)
        with pytest.raises(ValueError):
            WilsonInterval.compute(5, 0)
        with pytest.raises(ValueError):
            WilsonInterval.compute(5, 10, confidence=1.5)


class TestMeanCI:
    def test_basic(self):
        ci = MeanCI.compute([10.0, 12.0, 8.0, 11.0, 9.0], confidence=0.95)
        assert ci.n == 5
        assert ci.mean == pytest.approx(10.0)
        assert ci.lower < ci.mean < ci.upper

    def test_single_value_degenerate(self):
        ci = MeanCI.compute([42.0])
        assert ci.n == 1
        assert ci.mean == 42.0
        assert ci.lower == ci.upper == 42.0

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            MeanCI.compute([])

    def test_invalid_confidence_raises(self):
        with pytest.raises(ValueError):
            MeanCI.compute([1.0, 2.0], confidence=1.5)

    def test_more_data_shrinks_interval(self):
        small = MeanCI.compute([9.0, 10.0, 11.0])
        large = MeanCI.compute([9.0, 10.0, 11.0] * 10)
        assert (large.upper - large.lower) < (small.upper - small.lower)
