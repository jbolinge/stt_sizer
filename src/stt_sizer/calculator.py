from dataclasses import dataclass, field
from datetime import date


@dataclass
class SizerInputs:
    """All user-provided values for the STT position sizer."""

    # Required (no default)
    pnl_at_t60_atm: float
    lower_expiration_line: float

    # Editable with defaults
    number_of_lots: int = 1
    target_pct_of_t60: float = 0.70
    hedging_pct: float = 0.30
    num_long_puts: int = 2
    max_loss_multiplier: float = 2.0
    max_loss_pct_planned_capital: float = 0.10
    max_delta_lean_per_50k: float = 3.0

    # Date input
    trade_date: date = field(default_factory=date.today)


@dataclass
class SizerOutputs:
    """All calculated values."""

    gross_profit_target: float
    money_for_hedging: float
    lp_price_spx: float
    lp_price_es: float
    net_profit_target: float
    max_loss: float
    planned_capital: float
    net_return_60_dit: float
    annualized_return: float


def calculate(inputs: SizerInputs) -> SizerOutputs:
    gross_profit_target = inputs.pnl_at_t60_atm * inputs.target_pct_of_t60
    money_for_hedging = gross_profit_target * inputs.hedging_pct
    lp_price_spx = (
        money_for_hedging / (inputs.num_long_puts * 100)
        if inputs.num_long_puts
        else 0.0
    )
    lp_price_es = lp_price_spx * 2
    net_profit_target = gross_profit_target - money_for_hedging
    max_loss = gross_profit_target * inputs.max_loss_multiplier
    planned_capital = (
        max_loss / inputs.max_loss_pct_planned_capital
        if inputs.max_loss_pct_planned_capital
        else 0.0
    )
    net_return_60_dit = net_profit_target / planned_capital if planned_capital else 0.0
    annualized_return = net_return_60_dit * 6

    return SizerOutputs(
        gross_profit_target=gross_profit_target,
        money_for_hedging=money_for_hedging,
        lp_price_spx=lp_price_spx,
        lp_price_es=lp_price_es,
        net_profit_target=net_profit_target,
        max_loss=max_loss,
        planned_capital=planned_capital,
        net_return_60_dit=net_return_60_dit,
        annualized_return=annualized_return,
    )


@dataclass
class DeltaRange:
    classification: str
    lower: float
    upper: float


def calculate_delta_ranges(
    max_delta_lean_per_50k: float, lower_expiration_line: float
) -> list[DeltaRange]:
    max_deltas = max_delta_lean_per_50k * (lower_expiration_line / 50_000)
    return [
        DeltaRange("Very bearish", -max_deltas, -max_deltas * 3 / 5),
        DeltaRange("Mildly bearish", -max_deltas * 3 / 5, -max_deltas * 1 / 5),
        DeltaRange("Neutral", -max_deltas * 1 / 5, max_deltas * 1 / 5),
        DeltaRange("Mildly bullish", max_deltas * 1 / 5, max_deltas * 3 / 5),
        DeltaRange("Very bullish", max_deltas * 3 / 5, max_deltas),
    ]
