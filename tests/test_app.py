"""Application-level tests: parsing logic, file utilities, and conditional GUI tests."""

import os
from unittest.mock import MagicMock, patch

import pytest

from stt_sizer.file_utils import ask_directory


# ── Parsing logic tests (no GUI required) ────────────────────────
# These test the same parse logic used by SizerApp._read_float


def _parse_float(text: str, label: str = "Test") -> float:
    """Replicate the parsing logic from SizerApp._read_float."""
    text = text.strip().replace(",", "").replace("$", "").replace("%", "")
    if not text:
        raise ValueError(f"'{label}' is required.")
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"'{label}' must be a number, got: '{text}'")


def _parse_int(text: str, label: str = "Test") -> int:
    return int(_parse_float(text, label))


class TestParseFloat:
    def test_plain_number(self):
        assert _parse_float("1234.56") == pytest.approx(1234.56)

    def test_with_dollar_sign(self):
        assert _parse_float("$5,000.00") == pytest.approx(5000.0)

    def test_with_percent_sign(self):
        assert _parse_float("70%") == pytest.approx(70.0)

    def test_with_commas(self):
        assert _parse_float("1,234,567") == pytest.approx(1_234_567.0)

    def test_negative(self):
        assert _parse_float("-100.50") == pytest.approx(-100.50)

    def test_whitespace(self):
        assert _parse_float("  42  ") == pytest.approx(42.0)

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="required"):
            _parse_float("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="required"):
            _parse_float("   ")

    def test_non_numeric_raises(self):
        with pytest.raises(ValueError, match="must be a number"):
            _parse_float("abc")

    def test_mixed_invalid_raises(self):
        with pytest.raises(ValueError, match="must be a number"):
            _parse_float("12abc")


class TestParseInt:
    def test_integer(self):
        assert _parse_int("5") == 5

    def test_truncates_float(self):
        assert _parse_int("2.9") == 2

    def test_with_dollar(self):
        assert _parse_int("$3") == 3


# ── File dialog tests (mocked subprocess) ────────────────────────


class TestAskDirectory:
    @patch("stt_sizer.file_utils.shutil.which", return_value="/usr/bin/zenity")
    @patch("stt_sizer.file_utils.subprocess.run")
    def test_zenity_success(self, mock_run, mock_which):
        mock_run.return_value = MagicMock(returncode=0, stdout="/home/user/exports\n")
        result = ask_directory("Pick Folder")
        assert result == "/home/user/exports"
        mock_run.assert_called_once()

    @patch("stt_sizer.file_utils.shutil.which", return_value="/usr/bin/zenity")
    @patch("stt_sizer.file_utils.subprocess.run")
    def test_zenity_cancelled(self, mock_run, mock_which):
        mock_run.return_value = MagicMock(returncode=1, stdout="")
        result = ask_directory()
        assert result is None

    @patch("stt_sizer.file_utils.shutil.which", return_value=None)
    @patch("stt_sizer.file_utils.filedialog.askdirectory", return_value="/chosen/path")
    def test_tkinter_fallback(self, mock_dialog, mock_which):
        result = ask_directory()
        assert result == "/chosen/path"
        mock_dialog.assert_called_once()

    @patch("stt_sizer.file_utils.shutil.which", return_value=None)
    @patch("stt_sizer.file_utils.filedialog.askdirectory", return_value="")
    def test_tkinter_cancelled(self, mock_dialog, mock_which):
        result = ask_directory()
        assert result is None


# ── Conditional GUI tests (skip without display) ─────────────────

HAS_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


@pytest.mark.skipif(not HAS_DISPLAY, reason="No display available")
class TestSizerAppGUI:
    @pytest.fixture(autouse=True)
    def setup_app(self):
        import customtkinter as ctk

        ctk.set_appearance_mode("dark")
        from stt_sizer.app import SizerApp

        self.app = SizerApp()
        yield
        self.app.destroy()

    def test_app_instantiates(self):
        assert self.app is not None

    def test_input_entries_exist(self):
        expected_keys = [
            "pnl_at_t60_atm",
            "number_of_lots",
            "target_pct",
            "hedging_pct",
            "num_long_puts",
            "max_loss_multiplier",
            "max_loss_pct",
            "max_delta_lean",
            "lower_expiration_line",
        ]
        for key in expected_keys:
            assert key in self.app._input_entries, f"Missing input entry: {key}"

    def test_output_labels_exist(self):
        expected_keys = [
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
        for key in expected_keys:
            assert key in self.app._output_labels, f"Missing output label: {key}"

    def test_read_float_parses_entry(self):
        entry = self.app._input_entries["pnl_at_t60_atm"]
        entry.delete(0, "end")
        entry.insert(0, "$5,000.00")
        result = self.app._read_float("pnl_at_t60_atm", "P&L")
        assert result == pytest.approx(5000.0)

    def test_read_float_empty_raises(self):
        entry = self.app._input_entries["pnl_at_t60_atm"]
        entry.delete(0, "end")
        with pytest.raises(ValueError, match="required"):
            self.app._read_float("pnl_at_t60_atm", "P&L")

    def test_recalculate_with_valid_inputs(self):
        # Set required inputs
        for key, val in [
            ("pnl_at_t60_atm", "5000"),
            ("lower_expiration_line", "200000"),
        ]:
            entry = self.app._input_entries[key]
            entry.delete(0, "end")
            entry.insert(0, val)

        result = self.app._recalculate()
        assert result is not None
        inputs, outputs = result
        assert outputs.gross_profit_target == pytest.approx(3500.0)

    def test_recalculate_with_empty_inputs_returns_none(self):
        # Clear required field
        entry = self.app._input_entries["pnl_at_t60_atm"]
        entry.delete(0, "end")
        self.app._suppress_errors = True
        result = self.app._recalculate()
        assert result is None
