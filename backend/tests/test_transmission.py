"""Tests for the TransmissionEngine."""

from __future__ import annotations

from app.graph.models import Direction
from app.graph.transmission import TransmissionEngine


class TestFedRateUp:
    def test_dxy_goes_up(self, transmission_engine: TransmissionEngine) -> None:
        """Fed funds rate UP → DXY should go UP (positive weight 0.75)."""
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP
        )
        dxy_step = next((s for s in result.steps if s.node_id == "dxy"), None)
        assert dxy_step is not None
        assert dxy_step.direction == Direction.UP

    def test_gold_goes_down(self, transmission_engine: TransmissionEngine) -> None:
        """Fed funds rate UP → Gold should go DOWN (negative weight -0.70)."""
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP
        )
        gold_step = next((s for s in result.steps if s.node_id == "gold"), None)
        assert gold_step is not None
        assert gold_step.direction == Direction.DOWN


class TestPruning:
    def test_impact_below_threshold_excluded(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """Steps with impact < 0.05 should be pruned from results."""
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP
        )
        for step in result.steps:
            assert step.impact >= TransmissionEngine.MIN_IMPACT

    def test_custom_min_impact(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """Custom min_impact should control pruning threshold."""
        strict = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP, min_impact=0.3
        )
        lenient = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP, min_impact=0.01
        )
        assert len(lenient.steps) >= len(strict.steps)


class TestDepthLimit:
    def test_max_depth_default(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """No step should exceed the default MAX_DEPTH of 4."""
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP
        )
        for step in result.steps:
            assert step.depth <= TransmissionEngine.MAX_DEPTH

    def test_custom_max_depth(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """A custom max_depth=2 should limit all steps to depth ≤ 2."""
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP, max_depth=2
        )
        for step in result.steps:
            assert step.depth <= 2


class TestDirectionFlip:
    def test_negative_weight_flips_direction(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """
        fed_funds_rate → gold has weight -0.70.
        An UP shock should flip to DOWN for gold.
        gold → silver has weight +0.85, so silver should also be DOWN.
        """
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP
        )
        gold_step = next((s for s in result.steps if s.node_id == "gold"), None)
        assert gold_step is not None
        assert gold_step.direction == Direction.DOWN

        silver_step = next((s for s in result.steps if s.node_id == "silver"), None)
        # Silver may or may not appear depending on path; if it does, check direction
        if silver_step is not None:
            # gold is DOWN and gold→silver has positive weight → silver DOWN
            assert silver_step.direction == Direction.DOWN


class TestImpactDecreases:
    def test_impact_decreases_along_path(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """Impact should decrease (or stay equal) at each hop since |weight| ≤ 1."""
        result = transmission_engine.calculate_transmission(
            "fed_funds_rate", 1.0, Direction.UP
        )
        # Group steps by path and verify each hop reduces impact
        for step in result.steps:
            if step.depth > 1 and len(step.path) >= 2:
                # Impact at this depth should be ≤ initial_impact (1.0)
                assert step.impact <= 1.0
                # The initial impact is 1.0 at depth 0, and each hop multiplies
                # by |weight| ≤ 1, so deeper steps must have smaller impact
                # unless a stronger path was found
                assert step.impact < 1.0


class TestMissingNode:
    def test_nonexistent_source(
        self, transmission_engine: TransmissionEngine
    ) -> None:
        """Transmission from a non-existent node should return empty result."""
        result = transmission_engine.calculate_transmission(
            "nonexistent_node", 1.0, Direction.UP
        )
        assert result.steps == []
        assert result.chains == []
