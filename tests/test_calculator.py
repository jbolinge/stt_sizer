from datetime import date

import pytest

from stt_sizer.calculator import (
    DeltaRange,
    SizerInputs,
    SizerOutputs,
    calculate,
    calculate_delta_ranges,
)


class TestSizerInputsDefaults:
    def test_default_values(self):
        inputs = SizerInputs(pnl_at_t60_atm=5000.0, lower_expiration_line=200_000.0)
        assert inputs.number_of_lots == 1
        assert inputs.target_pct_of_t60 == 0.70
        assert inputs.hedging_pct == 0.30
        assert inputs.num_long_puts == 2
        assert inputs.max_loss_multiplier == 2.0
        assert inputs.max_loss_pct_planned_capital == 0.10
        assert inputs.max_delta_lean_per_50k == 3.0
        assert inputs.trade_date == date.today()


class TestCalculate:
    def test_known_values(self, sample_inputs: SizerInputs):
        out = calculate(sample_inputs)
        # gross = 5000 * 0.70 = 3500
        assert out.gross_profit_target == pytest.approx(3500.0)
        # hedging = 3500 * 0.30 = 1050
        assert out.money_for_hedging == pytest.approx(1050.0)
        # lp_spx = 1050 / (2 * 100) = 5.25
        assert out.lp_price_spx == pytest.approx(5.25)
        # lp_es = 5.25 * 2 = 10.50
        assert out.lp_price_es == pytest.approx(10.50)
        # net = 3500 - 1050 = 2450
        assert out.net_profit_target == pytest.approx(2450.0)
        # max_loss = 3500 * 2.0 = 7000
        assert out.max_loss == pytest.approx(7000.0)
        # planned_capital = 7000 / 0.10 = 70000
        assert out.planned_capital == pytest.approx(70_000.0)
        # net_return = 2450 / 70000
        assert out.net_return_60_dit == pytest.approx(0.035)
        # annualized = 0.035 * 6 = 0.21
        assert out.annualized_return == pytest.approx(0.21)

    def test_zero_long_puts(self, sample_inputs: SizerInputs):
        sample_inputs.num_long_puts = 0
        out = calculate(sample_inputs)
        assert out.lp_price_spx == 0.0
        assert out.lp_price_es == 0.0

    def test_zero_max_loss_pct(self, sample_inputs: SizerInputs):
        sample_inputs.max_loss_pct_planned_capital = 0.0
        out = calculate(sample_inputs)
        assert out.planned_capital == 0.0
        assert out.net_return_60_dit == 0.0
        assert out.annualized_return == 0.0

    def test_multiple_lots_does_not_affect_calculation(
        self, sample_inputs: SizerInputs
    ):
        """number_of_lots is stored but not used in calculate()."""
        out1 = calculate(sample_inputs)
        sample_inputs.number_of_lots = 5
        out5 = calculate(sample_inputs)
        assert out1.gross_profit_target == out5.gross_profit_target

    def test_linearity_in_pnl(self, sample_inputs: SizerInputs):
        """Doubling pnl_at_t60_atm should double all dollar outputs."""
        out1 = calculate(sample_inputs)
        sample_inputs.pnl_at_t60_atm *= 2
        out2 = calculate(sample_inputs)
        assert out2.gross_profit_target == pytest.approx(out1.gross_profit_target * 2)
        assert out2.net_profit_target == pytest.approx(out1.net_profit_target * 2)
        assert out2.max_loss == pytest.approx(out1.max_loss * 2)
        assert out2.planned_capital == pytest.approx(out1.planned_capital * 2)

    def test_returns_unchanged_by_pnl_scaling(self, sample_inputs: SizerInputs):
        """Return percentages should stay the same when pnl scales."""
        out1 = calculate(sample_inputs)
        sample_inputs.pnl_at_t60_atm *= 3
        out2 = calculate(sample_inputs)
        assert out2.net_return_60_dit == pytest.approx(out1.net_return_60_dit)
        assert out2.annualized_return == pytest.approx(out1.annualized_return)

    def test_output_is_sizer_outputs_type(self, sample_inputs: SizerInputs):
        out = calculate(sample_inputs)
        assert isinstance(out, SizerOutputs)


class TestCalculateDeltaRanges:
    def test_returns_five_ranges(self, sample_inputs: SizerInputs):
        ranges = calculate_delta_ranges(
            sample_inputs.max_delta_lean_per_50k,
            sample_inputs.lower_expiration_line,
        )
        assert len(ranges) == 5

    def test_classification_names(self, sample_delta_ranges: list[DeltaRange]):
        names = [r.classification for r in sample_delta_ranges]
        assert names == [
            "Very bearish",
            "Mildly bearish",
            "Neutral",
            "Mildly bullish",
            "Very bullish",
        ]

    def test_ordering_bearish_to_bullish(self, sample_delta_ranges: list[DeltaRange]):
        """Lower bounds should be monotonically increasing."""
        lowers = [r.lower for r in sample_delta_ranges]
        for i in range(1, len(lowers)):
            assert lowers[i] > lowers[i - 1]

    def test_neutral_is_symmetric(self, sample_delta_ranges: list[DeltaRange]):
        neutral = sample_delta_ranges[2]
        assert neutral.lower == pytest.approx(-neutral.upper)

    def test_known_max_deltas(self, sample_inputs: SizerInputs):
        # max_deltas = 3.0 * (200000 / 50000) = 12.0
        ranges = calculate_delta_ranges(
            sample_inputs.max_delta_lean_per_50k,
            sample_inputs.lower_expiration_line,
        )
        # Very bearish: -12 to -7.2
        assert ranges[0].lower == pytest.approx(-12.0)
        assert ranges[0].upper == pytest.approx(-7.2)
        # Very bullish: 7.2 to 12
        assert ranges[4].lower == pytest.approx(7.2)
        assert ranges[4].upper == pytest.approx(12.0)

    def test_zero_lower_expiration_line(self):
        ranges = calculate_delta_ranges(3.0, 0.0)
        for r in ranges:
            assert r.lower == 0.0
            assert r.upper == 0.0

    def test_each_range_is_delta_range(self, sample_delta_ranges: list[DeltaRange]):
        for r in sample_delta_ranges:
            assert isinstance(r, DeltaRange)

    def test_contiguous_ranges(self, sample_delta_ranges: list[DeltaRange]):
        """Each range's upper should equal the next range's lower."""
        for i in range(len(sample_delta_ranges) - 1):
            assert sample_delta_ranges[i].upper == pytest.approx(
                sample_delta_ranges[i + 1].lower
            )
