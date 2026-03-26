from pathlib import Path

from fpdf import FPDF

from .calculator import DeltaRange, SizerInputs, SizerOutputs
from .theme import (
    PDF_ACCENT_AMBER as ACCENT_AMBER,
    PDF_ACCENT_GREEN as ACCENT_GREEN,
    PDF_ACCENT_RED as ACCENT_RED,
    PDF_ACCENT_TEAL as ACCENT_TEAL,
    PDF_BORDER_LIGHT as BORDER_LIGHT,
    PDF_ROW_SHADE as ROW_SHADE,
    PDF_TEXT_DARK as TEXT_DARK,
    PDF_TEXT_LABEL as TEXT_LABEL,
)


class SizerPDF(FPDF):
    def __init__(self, trade_date: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.trade_date = trade_date

    def header(self):
        self.set_font("Helvetica", "B", 20)
        self.set_text_color(*ACCENT_TEAL)
        self.cell(0, 10, "Hedged STT Sizer", ln=True)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*TEXT_LABEL)
        self.cell(
            0,
            6,
            f"SPX Options  |  Trade Date: {self.trade_date}  |  Always use a delta neutral STT",
            ln=True,
        )
        # Rule line under header
        self.set_draw_color(*ACCENT_TEAL)
        self.set_line_width(0.5)
        y = self.get_y() + 2
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(6)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*TEXT_LABEL)
        self.cell(0, 10, f"Generated {self.trade_date}  |  Hedged STT Sizer", align="C")


def _draw_row(
    pdf: FPDF,
    label: str,
    value: str,
    label_w: float,
    value_w: float,
    h: float = 8,
    value_color: tuple = TEXT_DARK,
    bold_value: bool = False,
    shade: bool = False,
):
    y = pdf.get_y()
    x = pdf.get_x()

    if shade:
        pdf.set_fill_color(*ROW_SHADE)
        pdf.rect(x, y, label_w + value_w, h, "F")

    pdf.set_draw_color(*BORDER_LIGHT)

    # Label
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*TEXT_LABEL)
    pdf.set_xy(x, y)
    pdf.cell(label_w, h, f"  {label}", border="B")

    # Value
    pdf.set_font("Helvetica", "B" if bold_value else "", 10)
    pdf.set_text_color(*value_color)
    pdf.set_xy(x + label_w, y)
    pdf.cell(value_w, h, f"{value}  ", border="B", align="R")

    pdf.set_xy(x, y + h)


def _section_header(pdf: FPDF, text: str, width: float):
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*ACCENT_TEAL)
    x = pdf.get_x()
    pdf.cell(width, 8, text, new_x="LMARGIN", new_y="NEXT")
    # Thin accent line
    pdf.set_draw_color(*ACCENT_TEAL)
    pdf.set_line_width(0.4)
    pdf.line(x, pdf.get_y(), x + width, pdf.get_y())
    pdf.ln(1)
    pdf.set_x(x)


def _fmt_dollar(v: float) -> str:
    return f"${v:,.2f}"


def _fmt_pct(v: float) -> str:
    return f"{v * 100:.2f}%"


def generate_pdf(
    inputs: SizerInputs,
    outputs: SizerOutputs,
    delta_ranges: list[DeltaRange],
    base_path: str,
) -> str:
    path = Path(base_path).with_suffix(".pdf")

    pdf = SizerPDF(inputs.trade_date.isoformat())
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    left_x = pdf.l_margin
    label_w = 120
    value_w = 60
    total_w = label_w + value_w

    # === POSITION SIZING ===
    pdf.set_x(left_x)
    _section_header(pdf, "Position Sizing", total_w)

    rows = [
        ("Number of Lots", str(inputs.number_of_lots), TEXT_DARK, False, False),
        (
            "P&L at T+60 (ATM)",
            _fmt_dollar(inputs.pnl_at_t60_atm),
            ACCENT_TEAL,
            True,
            True,
        ),
        (
            "Target % of T+60 P&L",
            _fmt_pct(inputs.target_pct_of_t60),
            TEXT_DARK,
            False,
            False,
        ),
        (
            "Gross Profit Target",
            _fmt_dollar(outputs.gross_profit_target),
            ACCENT_GREEN,
            True,
            True,
        ),
        ("Hedging %", _fmt_pct(inputs.hedging_pct), TEXT_DARK, False, False),
        (
            "Money for Hedging",
            _fmt_dollar(outputs.money_for_hedging),
            ACCENT_AMBER,
            True,
            True,
        ),
        ("# Long Puts to Purchase", str(inputs.num_long_puts), TEXT_DARK, False, False),
        ("LP Price SPX", _fmt_dollar(outputs.lp_price_spx), ACCENT_AMBER, True, True),
        ("LP Price /ES", _fmt_dollar(outputs.lp_price_es), ACCENT_AMBER, True, False),
        (
            "Net Profit Target",
            _fmt_dollar(outputs.net_profit_target),
            ACCENT_GREEN,
            True,
            True,
        ),
        (
            "Max Loss Multiplier",
            f"{inputs.max_loss_multiplier:.1f}x",
            TEXT_DARK,
            False,
            False,
        ),
        ("Max Loss", _fmt_dollar(outputs.max_loss), ACCENT_RED, True, True),
        (
            "Max Loss as % of Planned Capital",
            _fmt_pct(inputs.max_loss_pct_planned_capital),
            TEXT_DARK,
            False,
            False,
        ),
        (
            "Planned Capital",
            _fmt_dollar(outputs.planned_capital),
            ACCENT_TEAL,
            True,
            True,
        ),
        (
            "Net Return (60 DIT)",
            _fmt_pct(outputs.net_return_60_dit),
            ACCENT_GREEN,
            True,
            False,
        ),
        (
            "Annualized Return",
            _fmt_pct(outputs.annualized_return),
            ACCENT_GREEN,
            True,
            True,
        ),
    ]

    for label, value, color, bold, shade in rows:
        pdf.set_x(left_x)
        _draw_row(
            pdf,
            label,
            value,
            label_w,
            value_w,
            value_color=color,
            bold_value=bold,
            shade=shade,
        )

    pdf.ln(8)

    # === DELTA REFERENCE ===
    pdf.set_x(left_x)
    _section_header(pdf, "Delta Reference", total_w)

    ref_rows = [
        (
            "Max Delta Lean / $50K LEL",
            f"{inputs.max_delta_lean_per_50k:.1f}",
            TEXT_DARK,
            False,
            False,
        ),
        (
            "Lower Expiration Line",
            f"${inputs.lower_expiration_line:,.0f}",
            ACCENT_TEAL,
            True,
            True,
        ),
    ]

    max_deltas = inputs.max_delta_lean_per_50k * (inputs.lower_expiration_line / 50_000)
    ref_rows.append(
        ("Computed Max Deltas", f"{max_deltas:.3f}", ACCENT_TEAL, True, False)
    )

    for label, value, color, bold, shade in ref_rows:
        pdf.set_x(left_x)
        _draw_row(
            pdf,
            label,
            value,
            label_w,
            value_w,
            value_color=color,
            bold_value=bold,
            shade=shade,
        )

    pdf.ln(6)

    # Delta ranges table
    pdf.set_x(left_x)
    _section_header(pdf, "Delta Ranges", total_w)

    col_class_w = 70
    col_num_w = 55

    # Table header
    y = pdf.get_y()
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*ACCENT_TEAL)
    pdf.set_draw_color(*BORDER_LIGHT)
    pdf.set_xy(left_x, y)
    pdf.cell(col_class_w, 7, "  Classification", border="B")
    pdf.cell(col_num_w, 7, "Lower", border="B", align="R")
    pdf.cell(col_num_w, 7, "Upper  ", border="B", align="R")
    pdf.ln()

    for i, dr in enumerate(delta_ranges):
        shade = i % 2 == 0
        y = pdf.get_y()
        if shade:
            pdf.set_fill_color(*ROW_SHADE)
            pdf.rect(left_x, y, col_class_w + col_num_w * 2, 7, "F")

        pdf.set_xy(left_x, y)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(*TEXT_DARK)
        pdf.cell(col_class_w, 7, f"  {dr.classification}")
        pdf.set_text_color(*TEXT_LABEL)
        pdf.cell(col_num_w, 7, f"{dr.lower:.3f}", align="R")
        pdf.cell(col_num_w, 7, f"{dr.upper:.3f}  ", align="R")
        pdf.ln()

    # Notes
    pdf.ln(4)
    pdf.set_x(left_x)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(*TEXT_LABEL)
    for note in [
        "Normally 3 deltas per $50K of LEL for a standard tranche.",
        "Ratio based on LEL defined above.",
    ]:
        pdf.set_x(left_x)
        pdf.cell(total_w, 5, note, new_x="LMARGIN", new_y="NEXT")

    pdf.output(str(path))
    return str(path)
