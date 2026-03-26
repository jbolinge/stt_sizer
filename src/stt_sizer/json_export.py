import json
from dataclasses import asdict
from pathlib import Path

from .calculator import DeltaRange, SizerInputs, SizerOutputs


def generate_json(
    inputs: SizerInputs,
    outputs: SizerOutputs,
    delta_ranges: list[DeltaRange],
    base_path: str,
) -> str:
    path = Path(base_path).with_suffix(".json")

    inputs_dict = asdict(inputs)
    inputs_dict["trade_date"] = inputs.trade_date.isoformat()

    outputs_dict = asdict(outputs)
    for key in (
        "gross_profit_target",
        "money_for_hedging",
        "lp_price_spx",
        "lp_price_es",
        "net_profit_target",
        "max_loss",
        "planned_capital",
    ):
        outputs_dict[key] = round(outputs_dict[key], 2)
    for key in ("net_return_60_dit", "annualized_return"):
        outputs_dict[key] = round(outputs_dict[key], 6)

    data = {**inputs_dict, **outputs_dict}

    path.write_text(json.dumps(data, indent=2))
    return str(path)
