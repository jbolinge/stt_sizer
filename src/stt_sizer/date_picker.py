import calendar as cal_mod
import tkinter as tk
from datetime import date, datetime

import customtkinter as ctk

from .theme import (
    BG_INPUT,
    BG_POPUP,
    BG_REQUIRED,
    BORDER_DEFAULT,
    TEAL,
    TEAL_DIM,
    TEXT_PRIMARY,
)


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
