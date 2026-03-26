from datetime import date

import pytest

from stt_sizer.calculator import (
    SizerInputs,
    SizerOutputs,
    calculate,
    calculate_delta_ranges,
)


@pytest.fixture
def sample_inputs() -> SizerInputs:
    return SizerInputs(
        pnl_at_t60_atm=5000.0,
        lower_expiration_line=200_000.0,
        number_of_lots=1,
        target_pct_of_t60=0.70,
        hedging_pct=0.30,
        num_long_puts=2,
        max_loss_multiplier=2.0,
        max_loss_pct_planned_capital=0.10,
        max_delta_lean_per_50k=3.0,
        trade_date=date(2026, 1, 15),
    )


@pytest.fixture
def sample_outputs(sample_inputs: SizerInputs) -> SizerOutputs:
    return calculate(sample_inputs)


@pytest.fixture
def sample_delta_ranges(sample_inputs: SizerInputs):
    return calculate_delta_ranges(
        sample_inputs.max_delta_lean_per_50k,
        sample_inputs.lower_expiration_line,
    )
