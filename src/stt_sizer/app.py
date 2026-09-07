import tkinter as tk
from datetime import date, datetime
from pathlib import Path

import customtkinter as ctk

from .calculator import SizerInputs, SizerOutputs, calculate, calculate_delta_ranges
from .date_picker import DatePicker
from .dialogs import show_error, show_info
from .file_utils import ask_directory
from .fonts import configure_fonts
from .json_export import generate_json
from .pdf_export import generate_pdf
from .theme import (
    AMBER,
    BG_DARK,
    BG_FRAME,
    BG_INPUT,
    BG_REQUIRED,
    BORDER_ACCENT,
    BORDER_DEFAULT,
    GREEN,
    RED,
    SELECT_BG,
    SELECT_FG,
    TEAL,
    TEAL_DIM,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


# ── Main Application ─────────────────────────────────────────────


class SizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Hedged STT Sizer — SPX Options")
        self.geometry("1140x920")
        self.minsize(1040, 860)
        self.configure(fg_color=BG_DARK)
        configure_fonts(self)
        self._configure_entry_selection()

        self._input_entries: dict[str, ctk.CTkEntry] = {}
        self._output_labels: dict[str, ctk.CTkLabel] = {}
        self._delta_labels: list[list[ctk.CTkLabel]] = []
        self._max_deltas_label: ctk.CTkLabel | None = None
        self._summary_labels: dict[str, ctk.CTkLabel] = {}
        self._date_picker: DatePicker | None = None
        self._export_path_var: tk.StringVar | None = None
        self._suppress_errors = True

        self._build_ui()
        self._bind_auto_calc()

        # Focus the P&L input so user can type immediately
        self.after(100, lambda: self._input_entries["pnl_at_t60_atm"].focus_set())

        # Custom tab order: P&L → Lower Expiration Line
        self._input_entries["pnl_at_t60_atm"].bind(
            "<Tab>", lambda e: self._focus_next("lower_expiration_line")
        )
        self._input_entries["lower_expiration_line"].bind(
            "<Tab>", lambda e: self._focus_next("target_pct")
        )

    # ── UI Construction ──────────────────────────────────────────

    def _build_ui(self):
        # Title bar
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            title_frame,
            text="Hedged STT Sizer",
            font=ctk.CTkFont(size=34, weight="bold"),
            text_color=TEAL,
        ).pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="Always use a delta neutral STT",
            font=ctk.CTkFont(size=16, slant="italic"),
            text_color=RED,
        ).pack(side="right", padx=(0, 8))

        ctk.CTkLabel(
            title_frame,
            text="SPX Options",
            font=ctk.CTkFont(size=18),
            text_color=TEXT_SECONDARY,
        ).pack(side="left", padx=(16, 0))

        # Date row
        date_frame = ctk.CTkFrame(self, fg_color="transparent")
        date_frame.pack(fill="x", padx=20, pady=(10, 4))
        ctk.CTkLabel(
            date_frame,
            text="Trade Date",
            font=ctk.CTkFont(size=18),
            text_color=TEXT_SECONDARY,
        ).pack(side="left")
        self._date_picker = DatePicker(date_frame, on_change=self._auto_recalculate)
        self._date_picker.pack(side="left", padx=(8, 0))

        # Separator
        ctk.CTkFrame(self, height=1, fg_color=BORDER_DEFAULT).pack(
            fill="x", padx=20, pady=(8, 4)
        )

        # Main content: two panels
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=4)
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)

        left_panel = self._build_left_panel(content)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        right_panel = self._build_right_panel(content)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        # Export bar
        export_frame = ctk.CTkFrame(self, fg_color=BG_FRAME, corner_radius=10)
        export_frame.pack(fill="x", padx=20, pady=(8, 16))

        inner_export = ctk.CTkFrame(export_frame, fg_color="transparent")
        inner_export.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(
            inner_export,
            text="Export File",
            font=ctk.CTkFont(size=18),
            text_color=TEXT_SECONDARY,
        ).pack(side="left")

        default_base = str(
            Path.home() / "Desktop" / f"{date.today().strftime('%Y-%m-%d')}_stt_size"
        )
        self._export_path_var = tk.StringVar(value=default_base)

        path_entry = ctk.CTkEntry(
            inner_export,
            height=38,
            fg_color=BG_INPUT,
            border_color=BORDER_DEFAULT,
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(size=16),
            corner_radius=6,
            textvariable=self._export_path_var,
        )
        path_entry.pack(side="left", fill="x", expand=True, padx=(8, 0))

        ctk.CTkButton(
            inner_export,
            text="\u25bc",
            width=38,
            height=38,
            fg_color=BG_INPUT,
            hover_color=BG_REQUIRED,
            border_color=BORDER_DEFAULT,
            border_width=1,
            font=ctk.CTkFont(size=14),
            corner_radius=6,
            command=self._browse_export_path,
        ).pack(side="left", padx=(4, 12))

        ctk.CTkButton(
            inner_export,
            text="Export PDF",
            command=self._export_pdf,
            fg_color=TEAL,
            hover_color=TEAL_DIM,
            width=150,
            height=40,
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            inner_export,
            text="Export JSON",
            command=self._export_json,
            fg_color=TEAL,
            hover_color=TEAL_DIM,
            width=150,
            height=40,
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")

    def _build_left_panel(self, parent) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color=BG_FRAME, corner_radius=10)
        self._section_label(frame, "Position Sizing")

        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_columnconfigure(1, weight=0)

        r = 0
        r = self._input_row(inner, r, "Number of Lots", "number_of_lots", "1")
        r = self._input_row(
            inner, r, "P&L at T+60 (ATM)", "pnl_at_t60_atm", "", required=True
        )
        r = self._input_row(inner, r, "Target % of T+60 P&L", "target_pct", "70")
        r = self._output_row(
            inner, r, "Gross Profit Target", "gross_profit_target", color=GREEN
        )

        r = self._separator_row(inner, r)

        r = self._input_row(inner, r, "Hedging %", "hedging_pct", "30")
        r = self._output_row(
            inner, r, "Money for Hedging", "money_for_hedging", color=AMBER
        )
        r = self._input_row(inner, r, "# Long Puts to Purchase", "num_long_puts", "2")
        r = self._output_row(inner, r, "LP Price SPX", "lp_price_spx", color=AMBER)
        r = self._output_row(inner, r, "LP Price /ES", "lp_price_es", color=AMBER)
        r = self._output_row(
            inner, r, "Net Profit Target", "net_profit_target", color=GREEN
        )

        r = self._separator_row(inner, r)

        r = self._input_row(inner, r, "Max Loss Multiplier", "max_loss_multiplier", "2")
        r = self._output_row(inner, r, "Max Loss", "max_loss", color=RED)
        r = self._input_row(
            inner, r, "Max Loss as % of Planned Capital", "max_loss_pct", "10"
        )
        r = self._output_row(
            inner, r, "Planned Capital", "planned_capital", color=TEAL, large=True
        )
        r = self._output_row(
            inner, r, "Net Return (60 DIT)", "net_return_60_dit", color=GREEN
        )
        r = self._output_row(
            inner, r, "Annualized Return", "annualized_return", color=GREEN
        )

        return frame

    def _build_right_panel(self, parent) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color=BG_FRAME, corner_radius=10)
        self._section_label(frame, "Delta Reference")

        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_columnconfigure(1, weight=0)

        r = 0
        r = self._input_row(
            inner, r, "Max Delta Lean / $50K LEL", "max_delta_lean", "3"
        )
        r = self._input_row(
            inner,
            r,
            "Lower Expiration Line",
            "lower_expiration_line",
            "",
            required=True,
        )

        # Computed max deltas
        ctk.CTkLabel(
            inner,
            text="Computed Max Deltas",
            font=ctk.CTkFont(size=18),
            text_color=TEXT_SECONDARY,
            anchor="w",
        ).grid(row=r, column=0, sticky="w", pady=(6, 2))
        self._max_deltas_label = ctk.CTkLabel(
            inner,
            text="—",
            font=ctk.CTkFont(size=19, weight="bold"),
            text_color=TEAL,
            anchor="e",
        )
        self._max_deltas_label.grid(
            row=r, column=1, sticky="e", pady=(6, 2), padx=(0, 4)
        )
        r += 1

        r = self._separator_row(inner, r)

        # Delta ranges table
        tbl_frame = ctk.CTkFrame(inner, fg_color="transparent")
        tbl_frame.grid(row=r, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        tbl_frame.grid_columnconfigure(0, weight=2)
        tbl_frame.grid_columnconfigure(1, weight=1)
        tbl_frame.grid_columnconfigure(2, weight=1)

        for col, text in enumerate(["Classification", "Lower", "Upper"]):
            ctk.CTkLabel(
                tbl_frame,
                text=text,
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=TEAL,
                anchor="w" if col == 0 else "e",
            ).grid(row=0, column=col, sticky="ew", padx=4, pady=(0, 4))

        self._delta_labels = []
        classifications = [
            "Very bearish",
            "Mildly bearish",
            "Neutral",
            "Mildly bullish",
            "Very bullish",
        ]
        for i, cls_name in enumerate(classifications):
            row_labels = []
            ctk.CTkLabel(
                tbl_frame,
                text=cls_name,
                font=ctk.CTkFont(size=16),
                text_color=TEXT_PRIMARY,
                anchor="w",
            ).grid(row=i + 1, column=0, sticky="w", padx=4, pady=2)
            for col in range(1, 3):
                lbl = ctk.CTkLabel(
                    tbl_frame,
                    text="—",
                    font=ctk.CTkFont(size=16),
                    text_color=TEXT_SECONDARY,
                    anchor="e",
                )
                lbl.grid(row=i + 1, column=col, sticky="e", padx=4, pady=2)
                row_labels.append(lbl)
            self._delta_labels.append(row_labels)

        r += 1

        # Notes
        r = self._separator_row(inner, r)
        notes_text = (
            "Normally 3 deltas per $50K of LEL\n"
            "for a standard tranche.\n"
            "Ratio based on LEL defined above."
        )
        ctk.CTkLabel(
            inner,
            text=notes_text,
            font=ctk.CTkFont(size=14, slant="italic"),
            text_color=TEXT_SECONDARY,
            anchor="w",
            justify="left",
        ).grid(row=r, column=0, columnspan=2, sticky="w", pady=(4, 0))
        r += 1

        # Key Metrics summary
        r = self._separator_row(inner, r)
        self._section_label_grid(inner, r, "Key Metrics")
        r += 1

        for key, label, color in [
            ("summary_gross_profit", "Gross Profit Target", GREEN),
            ("summary_max_loss", "Max Loss", RED),
        ]:
            ctk.CTkLabel(
                inner,
                text=label,
                font=ctk.CTkFont(size=16),
                text_color=TEXT_SECONDARY,
                anchor="w",
            ).grid(row=r, column=0, sticky="w", pady=(4, 2))
            lbl = ctk.CTkLabel(
                inner,
                text="—",
                font=ctk.CTkFont(size=24, weight="bold"),
                text_color=color,
                anchor="e",
            )
            lbl.grid(row=r, column=1, sticky="e", pady=(4, 2), padx=(8, 4))
            self._summary_labels[key] = lbl
            r += 1

        return frame

    # ── Widget Helpers ───────────────────────────────────────────

    def _section_label(self, parent, text: str):
        ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=TEAL,
            anchor="w",
        ).pack(fill="x", padx=12, pady=(10, 6))

    def _section_label_grid(self, parent, row: int, text: str):
        ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=TEAL,
            anchor="w",
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(4, 2))

    def _configure_entry_selection(self):
        """Restyle Tk's stock entry selection and caret for the dark palette.

        CTkEntry wraps a plain tkinter.Entry and leaves these at their X11
        defaults — a #c3c3c3 block behind black text, and a hairline caret.
        The option database reaches every Entry built after this point,
        including the ones inside the date picker and dialogs.
        """
        self.option_add("*Entry.selectBackground", SELECT_BG)
        self.option_add("*Entry.selectForeground", SELECT_FG)
        self.option_add("*Entry.selectBorderWidth", 0)
        self.option_add("*Entry.insertWidth", 2)
        self.option_add("*Entry.insertOffTime", 400)
        self.option_add("*Entry.insertOnTime", 700)

    def _make_entry(
        self, parent, width: int = 150, default: str = "", required: bool = False
    ) -> ctk.CTkEntry:
        entry = ctk.CTkEntry(
            parent,
            width=width,
            height=38,
            fg_color=BG_REQUIRED if required else BG_INPUT,
            border_color=BORDER_ACCENT if required else BORDER_DEFAULT,
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(size=18),
            corner_radius=6,
        )
        if default:
            entry.insert(0, default)
        return entry

    def _input_row(
        self,
        parent,
        row: int,
        label: str,
        key: str,
        default: str,
        required: bool = False,
    ) -> int:
        ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(size=18),
            text_color=TEXT_PRIMARY if required else TEXT_SECONDARY,
            anchor="w",
        ).grid(row=row, column=0, sticky="w", pady=(3, 1))

        entry = self._make_entry(parent, default=default, required=required)
        entry.grid(row=row, column=1, sticky="e", pady=(3, 1), padx=(8, 4))
        self._input_entries[key] = entry
        return row + 1

    def _output_row(
        self,
        parent,
        row: int,
        label: str,
        key: str,
        color: str = TEXT_PRIMARY,
        large: bool = False,
    ) -> int:
        ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(size=18),
            text_color=TEXT_SECONDARY,
            anchor="w",
        ).grid(row=row, column=0, sticky="w", pady=(3, 1))

        lbl = ctk.CTkLabel(
            parent,
            text="—",
            font=ctk.CTkFont(size=22 if large else 19, weight="bold"),
            text_color=color,
            anchor="e",
        )
        lbl.grid(row=row, column=1, sticky="e", pady=(3, 1), padx=(8, 4))
        self._output_labels[key] = lbl
        return row + 1

    def _separator_row(self, parent, row: int) -> int:
        sep = ctk.CTkFrame(parent, height=1, fg_color=BORDER_DEFAULT)
        sep.grid(row=row, column=0, columnspan=2, sticky="ew", pady=4)
        return row + 1

    def _focus_next(self, key: str):
        self._input_entries[key].focus_set()
        return "break"  # prevent default tab behavior

    # ── Auto-calculate binding ───────────────────────────────────

    def _bind_auto_calc(self):
        for entry in self._input_entries.values():
            entry.bind("<KeyRelease>", lambda e: self._auto_recalculate())

    def _auto_recalculate(self):
        self._suppress_errors = True
        self._recalculate()
        self._suppress_errors = False
        self._sync_export_filename()

    def _sync_export_filename(self):
        """Keep the export filename in sync with the trade date."""
        assert self._date_picker is not None
        date_str = self._date_picker.get().strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return
        current = Path(self._export_path_var.get().strip())
        new_name = f"{date_str}_stt_size"
        self._export_path_var.set(str(current.parent / new_name))

    # ── Logic ────────────────────────────────────────────────────

    def _read_float(self, key: str, label: str) -> float:
        text = self._input_entries[key].get().strip()
        text = text.replace(",", "").replace("$", "").replace("%", "")
        if not text:
            raise ValueError(f"'{label}' is required.")
        try:
            return float(text)
        except ValueError:
            raise ValueError(f"'{label}' must be a number, got: '{text}'")

    def _read_int(self, key: str, label: str) -> int:
        return int(self._read_float(key, label))

    def _build_inputs(self) -> SizerInputs:
        assert self._date_picker is not None
        date_str = self._date_picker.get().strip()
        try:
            trade_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Trade date must be YYYY-MM-DD format.")

        return SizerInputs(
            pnl_at_t60_atm=self._read_float("pnl_at_t60_atm", "P&L at T+60 (ATM)"),
            lower_expiration_line=self._read_float(
                "lower_expiration_line", "Lower Expiration Line"
            ),
            number_of_lots=self._read_int("number_of_lots", "Number of Lots"),
            target_pct_of_t60=self._read_float("target_pct", "Target % of T+60 P&L")
            / 100,
            hedging_pct=self._read_float("hedging_pct", "Hedging %") / 100,
            num_long_puts=self._read_int("num_long_puts", "# Long Puts"),
            max_loss_multiplier=self._read_float(
                "max_loss_multiplier", "Max Loss Multiplier"
            ),
            max_loss_pct_planned_capital=self._read_float(
                "max_loss_pct", "Max Loss % of Capital"
            )
            / 100,
            max_delta_lean_per_50k=self._read_float(
                "max_delta_lean", "Max Delta Lean / $50K LEL"
            ),
            trade_date=trade_date,
        )

    def _recalculate(self) -> tuple[SizerInputs, SizerOutputs] | None:
        try:
            inputs = self._build_inputs()
        except ValueError as e:
            if not self._suppress_errors:
                show_error(self, "Input Error", str(e))
            return None

        outputs = calculate(inputs)
        delta_ranges = calculate_delta_ranges(
            inputs.max_delta_lean_per_50k, inputs.lower_expiration_line
        )

        fmt = {
            "gross_profit_target": f"${outputs.gross_profit_target:,.2f}",
            "money_for_hedging": f"${outputs.money_for_hedging:,.2f}",
            "lp_price_spx": f"${outputs.lp_price_spx:,.2f}",
            "lp_price_es": f"${outputs.lp_price_es:,.2f}",
            "net_profit_target": f"${outputs.net_profit_target:,.2f}",
            "max_loss": f"${outputs.max_loss:,.2f}",
            "planned_capital": f"${outputs.planned_capital:,.2f}",
            "net_return_60_dit": f"{outputs.net_return_60_dit * 100:.2f}%",
            "annualized_return": f"{outputs.annualized_return * 100:.2f}%",
        }
        for key, text in fmt.items():
            self._output_labels[key].configure(text=text)

        max_deltas = inputs.max_delta_lean_per_50k * (
            inputs.lower_expiration_line / 50_000
        )
        if self._max_deltas_label is not None:
            self._max_deltas_label.configure(text=f"{max_deltas:.3f}")

        for i, dr in enumerate(delta_ranges):
            self._delta_labels[i][0].configure(text=f"{dr.lower:.3f}")
            self._delta_labels[i][1].configure(text=f"{dr.upper:.3f}")

        self._summary_labels["summary_gross_profit"].configure(
            text=f"${outputs.gross_profit_target:,.2f}"
        )
        self._summary_labels["summary_max_loss"].configure(
            text=f"${outputs.max_loss:,.2f}"
        )

        return inputs, outputs

    def _browse_export_path(self):
        current = Path(self._export_path_var.get().strip())
        chosen = ask_directory("Select Export Folder")
        if chosen:
            self._export_path_var.set(str(Path(chosen) / current.name))

    def _get_export_context(self):
        base_path = self._export_path_var.get().strip()
        if not base_path:
            show_error(self, "Export Error", "Export file path is empty.")
            return None
        p = Path(base_path)
        if not p.parent.is_dir():
            show_error(self, "Export Error", f"Directory does not exist:\n{p.parent}")
            return None

        self._suppress_errors = False
        result = self._recalculate()
        self._suppress_errors = True
        if result is None:
            return None

        inputs, outputs = result
        delta_ranges = calculate_delta_ranges(
            inputs.max_delta_lean_per_50k, inputs.lower_expiration_line
        )
        return inputs, outputs, delta_ranges, base_path

    def _export_pdf(self):
        ctx = self._get_export_context()
        if ctx is None:
            return
        inputs, outputs, delta_ranges, base_path = ctx
        try:
            pdf_path = generate_pdf(inputs, outputs, delta_ranges, base_path)
            show_info(self, "PDF Exported", pdf_path)
        except Exception as e:
            show_error(self, "Export Error", str(e))

    def _export_json(self):
        ctx = self._get_export_context()
        if ctx is None:
            return
        inputs, outputs, delta_ranges, base_path = ctx
        try:
            json_path = generate_json(inputs, outputs, delta_ranges, base_path)
            show_info(self, "JSON Exported", json_path)
        except Exception as e:
            show_error(self, "Export Error", str(e))
