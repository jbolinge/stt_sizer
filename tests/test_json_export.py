import json
from pathlib import Path

import pytest

from stt_sizer.calculator import SizerInputs, SizerOutputs, calculate, calculate_delta_ranges
from stt_sizer.json_export import generate_json


@pytest.fixture
def export_result(
    sample_inputs: SizerInputs,
    sample_outputs: SizerOutputs,
    sample_delta_ranges,
    tmp_path: Path,
) -> tuple[str, dict]:
    base = str(tmp_path / "test_export")
    path = generate_json(sample_inputs, sample_outputs, sample_delta_ranges, base)
    data = json.loads(Path(path).read_text())
    return path, data


class TestGenerateJson:
    def test_creates_file(self, export_result):
        path, _ = export_result
        assert Path(path).exists()

    def test_json_extension(self, export_result):
        path, _ = export_result
        assert path.endswith(".json")

    def test_existing_json_extension_not_doubled(
        self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path
    ):
        base = str(tmp_path / "export.json")
        path = generate_json(sample_inputs, sample_outputs, sample_delta_ranges, base)
        assert path.endswith(".json")
        assert not path.endswith(".json.json")

    def test_valid_json(self, export_result):
        path, _ = export_result
        data = json.loads(Path(path).read_text())
        assert isinstance(data, dict)

    def test_contains_input_keys(self, export_result):
        _, data = export_result
        input_keys = [
            "pnl_at_t60_atm",
            "lower_expiration_line",
            "number_of_lots",
            "target_pct_of_t60",
            "hedging_pct",
            "num_long_puts",
            "max_loss_multiplier",
            "max_loss_pct_planned_capital",
            "max_delta_lean_per_50k",
            "trade_date",
        ]
        for key in input_keys:
            assert key in data

    def test_contains_output_keys(self, export_result):
        _, data = export_result
        output_keys = [
            "gross_profit_target",
            "money_for_hedging",
            "lp_price_spx",
            "lp_price_es",
            "net_profit_target",
            "max_loss",
            "planned_capital",
            "net_return_60_dit",
            "annualized_return",
        ]
        for key in output_keys:
            assert key in data

    def test_trade_date_is_iso_string(self, export_result):
        _, data = export_result
        assert data["trade_date"] == "2026-01-15"

    def test_dollar_values_rounded_to_2_decimals(self, export_result):
        _, data = export_result
        dollar_keys = [
            "gross_profit_target",
            "money_for_hedging",
            "lp_price_spx",
            "lp_price_es",
            "net_profit_target",
            "max_loss",
            "planned_capital",
        ]
        for key in dollar_keys:
            val = data[key]
            assert val == round(val, 2), f"{key} not rounded to 2 decimals"

    def test_pct_values_rounded_to_6_decimals(self, export_result):
        _, data = export_result
        pct_keys = ["net_return_60_dit", "annualized_return"]
        for key in pct_keys:
            val = data[key]
            assert val == round(val, 6), f"{key} not rounded to 6 decimals"

    def test_returns_file_path_string(self, export_result):
        path, _ = export_result
        assert isinstance(path, str)
