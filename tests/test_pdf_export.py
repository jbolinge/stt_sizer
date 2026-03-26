from pathlib import Path

import pytest

from stt_sizer.calculator import SizerInputs, SizerOutputs
from stt_sizer.pdf_export import _fmt_dollar, _fmt_pct, generate_pdf


class TestFmtDollar:
    def test_positive(self):
        assert _fmt_dollar(1234.56) == "$1,234.56"

    def test_zero(self):
        assert _fmt_dollar(0.0) == "$0.00"

    def test_negative(self):
        assert _fmt_dollar(-500.0) == "$-500.00"

    def test_large_number(self):
        assert _fmt_dollar(1_000_000.0) == "$1,000,000.00"

    def test_rounds_to_two_decimals(self):
        assert _fmt_dollar(3.456) == "$3.46"


class TestFmtPct:
    def test_zero(self):
        assert _fmt_pct(0.0) == "0.00%"

    def test_half(self):
        assert _fmt_pct(0.5) == "50.00%"

    def test_one(self):
        assert _fmt_pct(1.0) == "100.00%"

    def test_small_fraction(self):
        assert _fmt_pct(0.035) == "3.50%"

    def test_negative(self):
        assert _fmt_pct(-0.10) == "-10.00%"


class TestGeneratePdf:
    def test_creates_file(
        self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path
    ):
        base = str(tmp_path / "report")
        path = generate_pdf(
            sample_inputs, sample_outputs, sample_delta_ranges, base
        )
        assert Path(path).exists()

    def test_pdf_extension(
        self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path
    ):
        base = str(tmp_path / "report")
        path = generate_pdf(
            sample_inputs, sample_outputs, sample_delta_ranges, base
        )
        assert path.endswith(".pdf")

    def test_valid_pdf_header(
        self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path
    ):
        base = str(tmp_path / "report")
        path = generate_pdf(
            sample_inputs, sample_outputs, sample_delta_ranges, base
        )
        with open(path, "rb") as f:
            header = f.read(4)
        assert header == b"%PDF"

    def test_nontrivial_size(
        self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path
    ):
        base = str(tmp_path / "report")
        path = generate_pdf(
            sample_inputs, sample_outputs, sample_delta_ranges, base
        )
        size = Path(path).stat().st_size
        assert size > 1024

    def test_returns_path_string(
        self, sample_inputs, sample_outputs, sample_delta_ranges, tmp_path
    ):
        base = str(tmp_path / "report")
        path = generate_pdf(
            sample_inputs, sample_outputs, sample_delta_ranges, base
        )
        assert isinstance(path, str)
