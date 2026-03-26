# Hedged STT Sizer

A desktop application for calculating optimal position sizing for SPX Short Straddle (STT) options strategies.

## Features

- Real-time position sizing calculations as you type
- Gross/net profit targets, hedging costs, and max loss exposure
- Capital requirements and return metrics (60-day and annualized)
- Delta range reference table (very bearish to very bullish)
- PDF and JSON export
- Modern dark-themed UI

## Installation

Requires **Python 3.11+** and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/jbolinge/stt_sizer.git
cd stt_sizer
uv sync
```

## Usage

```bash
uv run stt-sizer
```

Enter your P&L at T+60 ATM and lower expiration line (required fields), then adjust lots, target %, hedging %, and other parameters as needed. Results update automatically.

Use the **Export** buttons to save your sizing results as PDF or JSON.

## License

This project is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE) for details.

## Author

Jason Olinger — jasonolinger@fastmail.com
