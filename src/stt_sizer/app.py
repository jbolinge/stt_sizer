import calendar as cal_mod
import subprocess
import shutil
import tkinter as tk
import tkinter.filedialog as filedialog
from datetime import date, datetime
from pathlib import Path

import customtkinter as ctk

from .calculator import SizerInputs, SizerOutputs, calculate, calculate_delta_ranges
from .json_export import generate_json
from .pdf_export import generate_pdf

# Color palette
TEAL = "#0f9b8e"
TEAL_DIM = "#0a7068"
GREEN = "#50c8a0"
RED = "#dc5050"
AMBER = "#e8a838"
TEXT_PRIMARY = "#dcdce6"
TEXT_SECONDARY = "#a0a0af"
BG_DARK = "#14142a"
BG_FRAME = "#1e1e36"
BG_INPUT = "#2a2a46"
BG_REQUIRED = "#32325a"
BG_POPUP = "#1a1a34"
BORDER_ACCENT = "#0f9b8e"
BORDER_DEFAULT = "#3c3c5a"


# ── Custom Message Dialog ────────────────────────────────────────


class MessageDialog(ctk.CTkToplevel):
    """Dark-themed message dialog replacing tkinter messagebox."""

    def __init__(self, parent, title: str, message: str, is_error: bool = False):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.configure(fg_color=BG_POPUP)
        self.resizable(False, False)
        self.attributes("-topmost", True)

        # Content
        pad = ctk.CTkFrame(self, fg_color="transparent")
        pad.pack(fill="both", expand=True, padx=24, pady=(20, 12))

        accent = RED if is_error else TEAL
        ctk.CTkLabel(
            pad,
            text=title,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=accent,
        ).pack(anchor="w")

        ctk.CTkLabel(
            pad,
            text=message,
            font=ctk.CTkFont(size=15),
            text_color=TEXT_PRIMARY,
            wraplength=380,
            justify="left",
            anchor="w",
        ).pack(anchor="w", pady=(10, 0))

        # OK button
        ctk.CTkButton(
            self,
            text="OK",
            width=100,
            height=38,
            fg_color=accent,
            hover_color=TEAL_DIM if not is_error else "#a03030",
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.destroy,
        ).pack(pady=(4, 16))

        # Position centered on parent
        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 420)
        h = self.winfo_reqheight()
        px = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
        self.geometry(f"{w}x{h}+{px}+{py}")
        self.deiconify()

        self.grab_set()
        self.bind("<Return>", lambda e: self.destroy())
        self.focus_set()


def _show_info(parent, title: str, message: str):
    MessageDialog(parent, title, message, is_error=False)


def _show_error(parent, title: str, message: str):
    MessageDialog(parent, title, message, is_error=True)


# ── Custom Calendar Popup ────────────────────────────────────────


class CalendarPopup(ctk.CTkToplevel):
    """Modern dark-themed calendar popup built with customtkinter."""

    DAY_NAMES = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]

    def __init__(self, parent, current_date: date, on_select):
        super().__init__(parent)
        # Hide initially to prevent black square flash at 0,0
        self.withdraw()
        self.overrideredirect(True)
        self.configure(fg_color=BG_POPUP)
        self.attributes("-topmost", True)

        self._on_select = on_select
        self._view_year = current_date.year
        self._view_month = current_date.month
        self._selected = current_date

        self._build()

        # Position below parent widget after building content
        self.update_idletasks()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty() + parent.winfo_height() + 4
        self.geometry(f"+{px}+{py}")

        # Now show the fully positioned popup
        self.deiconify()

        # Close when clicking outside
        self.bind("<FocusOut>", self._on_focus_out)
        self.focus_set()
        self.grab_set()

    def _on_focus_out(self, event):
        # Only close if focus left the toplevel entirely
        try:
            focus = self.focus_get()
            if focus and str(focus).startswith(str(self)):
                return
        except KeyError:
            pass
        self.after(100, self._safe_close)

    def _safe_close(self):
        try:
            focus = self.focus_get()
            if focus and str(focus).startswith(str(self)):
                return
        except (KeyError, tk.TclError):
            pass
        self.grab_release()
        self.destroy()

    def _build(self):
        # Outer border frame
        border = ctk.CTkFrame(self, fg_color=BORDER_DEFAULT, corner_radius=10)
        border.pack(padx=1, pady=1)
        container = ctk.CTkFrame(border, fg_color=BG_POPUP, corner_radius=9)
        container.pack(padx=1, pady=1)

        # Navigation row
        nav = ctk.CTkFrame(container, fg_color="transparent")
        nav.pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkButton(
            nav,
            text="\u25c0",
            width=36,
            height=32,
            fg_color=BG_INPUT,
            hover_color=BG_REQUIRED,
            font=ctk.CTkFont(size=16),
            corner_radius=6,
            command=self._prev_month,
        ).pack(side="left")

        self._month_label = ctk.CTkLabel(
            nav,
            text="",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=TEXT_PRIMARY,
        )
        self._month_label.pack(side="left", expand=True)

        ctk.CTkButton(
            nav,
            text="\u25b6",
            width=36,
            height=32,
            fg_color=BG_INPUT,
            hover_color=BG_REQUIRED,
            font=ctk.CTkFont(size=16),
            corner_radius=6,
            command=self._next_month,
        ).pack(side="right")

        # Day-of-week headers
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", padx=8)
        for i, name in enumerate(self.DAY_NAMES):
            ctk.CTkLabel(
                header,
                text=name,
                width=40,
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=TEAL,
            ).grid(row=0, column=i, padx=1, pady=(2, 4))

        # Day grid
        self._day_frame = ctk.CTkFrame(container, fg_color="transparent")
        self._day_frame.pack(fill="x", padx=8, pady=(0, 8))

        self._refresh()

    def _refresh(self):
        for widget in self._day_frame.winfo_children():
            widget.destroy()

        self._month_label.configure(
            text=f"{cal_mod.month_name[self._view_month]}  {self._view_year}"
        )

        first_weekday, num_days = cal_mod.monthrange(self._view_year, self._view_month)
        # Monday = 0 in calendar module

        day = 1
        for row in range(6):
            if day > num_days:
                break
            for col in range(7):
                if row == 0 and col < first_weekday:
                    ctk.CTkLabel(self._day_frame, text="", width=40, height=34).grid(
                        row=row, column=col, padx=1, pady=1
                    )
                    continue
                if day > num_days:
                    break

                d = day
                is_selected = (
                    d == self._selected.day
                    and self._view_month == self._selected.month
                    and self._view_year == self._selected.year
                )
                is_today = (
                    d == date.today().day
                    and self._view_month == date.today().month
                    and self._view_year == date.today().year
                )

                if is_selected:
                    fg = TEAL
                    text_c = "white"
                    hover = TEAL_DIM
                elif is_today:
                    fg = BG_REQUIRED
                    text_c = TEAL
                    hover = BG_INPUT
                else:
                    fg = "transparent"
                    text_c = TEXT_PRIMARY
                    hover = BG_INPUT

                btn = ctk.CTkButton(
                    self._day_frame,
                    text=str(d),
                    width=40,
                    height=34,
                    fg_color=fg,
                    hover_color=hover,
                    text_color=text_c,
                    font=ctk.CTkFont(size=15),
                    corner_radius=6,
                    command=lambda dd=d: self._pick(dd),
                )
                btn.grid(row=row, column=col, padx=1, pady=1)
                day += 1

    def _pick(self, day: int):
        selected = date(self._view_year, self._view_month, day)
        self.grab_release()
        self.destroy()
        self._on_select(selected)

    def _prev_month(self):
        if self._view_month == 1:
            self._view_month = 12
            self._view_year -= 1
        else:
            self._view_month -= 1
        self._refresh()

    def _next_month(self):
        if self._view_month == 12:
            self._view_month = 1
            self._view_year += 1
        else:
            self._view_month += 1
        self._refresh()


class DatePicker(ctk.CTkFrame):
    """Date entry with a modern calendar popup button."""

    def __init__(self, parent, on_change=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._on_change = on_change

        self._var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self._var.trace_add("write", self._notify_change)

        self._entry = ctk.CTkEntry(
            self,
            width=160,
            height=38,
            fg_color=BG_INPUT,
            border_color=BORDER_DEFAULT,
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(size=18),
            corner_radius=6,
            textvariable=self._var,
        )
        self._entry.pack(side="left")

        self._btn = ctk.CTkButton(
            self,
            text="\u25bc",
            width=38,
            height=38,
            fg_color=BG_INPUT,
            hover_color=BG_REQUIRED,
            border_color=BORDER_DEFAULT,
            border_width=1,
            font=ctk.CTkFont(size=14),
            corner_radius=6,
            command=self._open_calendar,
        )
        self._btn.pack(side="left", padx=(4, 0))

        self._popup: CalendarPopup | None = None

    def get(self) -> str:
        return self._var.get()

    def _notify_change(self, *_args):
        if self._on_change:
            self._on_change()

    def _open_calendar(self):
        if self._popup is not None:
            try:
                if self._popup.winfo_exists():
                    self._popup.grab_release()
                    self._popup.destroy()
                    self._popup = None
                    return
            except tk.TclError:
                pass

        try:
            current = datetime.strptime(self._var.get(), "%Y-%m-%d").date()
        except ValueError:
            current = date.today()

        self._popup = CalendarPopup(self._entry, current, self._on_date_selected)

    def _on_date_selected(self, selected: date):
        self._var.set(selected.strftime("%Y-%m-%d"))
        self._popup = None


# ── File dialog helper ───────────────────────────────────────────


def _ask_directory(title: str = "Select Export Folder") -> str | None:
    """Use zenity for a modern GTK dialog if available, else fall back to tkinter."""
    if shutil.which("zenity"):
        try:
            result = subprocess.run(
                ["zenity", "--file-selection", "--directory", f"--title={title}"],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return None  # user cancelled
        except (subprocess.TimeoutExpired, OSError):
            pass
    return filedialog.askdirectory(title=title) or None


# ── Main Application ─────────────────────────────────────────────


class SizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Hedged STT Sizer — SPX Options")
        self.geometry("1140x920")
        self.minsize(1040, 860)
        self.configure(fg_color=BG_DARK)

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
                _show_error(self, "Input Error", str(e))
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
        chosen = _ask_directory("Select Export Folder")
        if chosen:
            self._export_path_var.set(str(Path(chosen) / current.name))

    def _get_export_context(self):
        base_path = self._export_path_var.get().strip()
        if not base_path:
            _show_error(self, "Export Error", "Export file path is empty.")
            return None
        p = Path(base_path)
        if not p.parent.is_dir():
            _show_error(self, "Export Error", f"Directory does not exist:\n{p.parent}")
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
            _show_info(self, "PDF Exported", pdf_path)
        except Exception as e:
            _show_error(self, "Export Error", str(e))

    def _export_json(self):
        ctx = self._get_export_context()
        if ctx is None:
            return
        inputs, outputs, delta_ranges, base_path = ctx
        try:
            json_path = generate_json(inputs, outputs, delta_ranges, base_path)
            _show_info(self, "JSON Exported", json_path)
        except Exception as e:
            _show_error(self, "Export Error", str(e))
