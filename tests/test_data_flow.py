"""Integration tests: full pipeline from inputs through calculation to export."""

import json
from pathlib import Path

import pytest

from stt_sizer.calculator import SizerInputs, calculate, calculate_delta_ranges
from stt_sizer.json_export import generate_json
from stt_sizer.pdf_export import generate_pdf


class TestFullPipeline:
    def test_json_pipeline(self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path):
        """End-to-end: inputs → calculate → generate_json → valid JSON with correct values."""
        path = generate_json(
            sample_inputs, sample_outputs, sample_delta_ranges,
            str(tmp_path / "pipeline_test"),
        )
        data = json.loads(Path(path).read_text())

        assert data["gross_profit_target"] == pytest.approx(3500.0)
        assert data["net_profit_target"] == pytest.approx(2450.0)
        assert data["max_loss"] == pytest.approx(7000.0)
        assert data["planned_capital"] == pytest.approx(70_000.0)
        assert data["trade_date"] == "2026-01-15"

    def test_pdf_pipeline(self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path):
        """End-to-end: inputs → calculate → generate_pdf → valid PDF file."""
        path = generate_pdf(
            sample_inputs, sample_outputs, sample_delta_ranges,
            str(tmp_path / "pipeline_test"),
        )
        content = Path(path).read_bytes()
        assert content[:4] == b"%PDF"
        assert len(content) > 1024


class TestLinearityAndConsistency:
    def test_double_pnl_doubles_dollar_outputs(self, sample_inputs):
        """Scaling P&L should scale dollar outputs proportionally."""
        out1 = calculate(sample_inputs)

        sample_inputs.pnl_at_t60_atm *= 2
        out2 = calculate(sample_inputs)

        assert out2.gross_profit_target == pytest.approx(out1.gross_profit_target * 2)
        assert out2.money_for_hedging == pytest.approx(out1.money_for_hedging * 2)
        assert out2.lp_price_spx == pytest.approx(out1.lp_price_spx * 2)
        assert out2.net_profit_target == pytest.approx(out1.net_profit_target * 2)
        assert out2.max_loss == pytest.approx(out1.max_loss * 2)
        assert out2.planned_capital == pytest.approx(out1.planned_capital * 2)

    def test_delta_ranges_scale_with_lel(self, sample_inputs):
        """Doubling LEL should double all delta range bounds."""
        ranges1 = calculate_delta_ranges(
            sample_inputs.max_delta_lean_per_50k,
            sample_inputs.lower_expiration_line,
        )
        ranges2 = calculate_delta_ranges(
            sample_inputs.max_delta_lean_per_50k,
            sample_inputs.lower_expiration_line * 2,
        )
        for r1, r2 in zip(ranges1, ranges2):
            assert r2.lower == pytest.approx(r1.lower * 2)
            assert r2.upper == pytest.approx(r1.upper * 2)

    def test_json_and_calculator_agree(self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path):
        """JSON export values should match calculator outputs after rounding."""
        path = generate_json(
            sample_inputs, sample_outputs, sample_delta_ranges,
            str(tmp_path / "agree_test"),
        )
        data = json.loads(Path(path).read_text())

        assert data["gross_profit_target"] == round(sample_outputs.gross_profit_target, 2)
        assert data["net_profit_target"] == round(sample_outputs.net_profit_target, 2)
        assert data["max_loss"] == round(sample_outputs.max_loss, 2)
        assert data["planned_capital"] == round(sample_outputs.planned_capital, 2)
        assert data["annualized_return"] == round(sample_outputs.annualized_return, 6)


class TestEdgeCasePipelines:
    def test_zero_pnl_pipeline(self, tmp_path):
        """Pipeline works with zero P&L — all outputs should be zero."""
        inputs = SizerInputs(pnl_at_t60_atm=0.0, lower_expiration_line=200_000.0)
        outputs = calculate(inputs)
        ranges = calculate_delta_ranges(
            inputs.max_delta_lean_per_50k, inputs.lower_expiration_line
        )

        path = generate_json(inputs, outputs, ranges, str(tmp_path / "zero_pnl"))
        data = json.loads(Path(path).read_text())
        assert data["gross_profit_target"] == 0.0
        assert data["net_profit_target"] == 0.0

    def test_minimal_inputs_pipeline(self, tmp_path):
        """Pipeline works with only required inputs (all defaults)."""
        inputs = SizerInputs(pnl_at_t60_atm=1000.0, lower_expiration_line=50_000.0)
        outputs = calculate(inputs)
        ranges = calculate_delta_ranges(
            inputs.max_delta_lean_per_50k, inputs.lower_expiration_line
        )

        json_path = generate_json(inputs, outputs, ranges, str(tmp_path / "minimal"))
        pdf_path = generate_pdf(inputs, outputs, ranges, str(tmp_path / "minimal"))

        assert Path(json_path).exists()
        assert Path(pdf_path).exists()
