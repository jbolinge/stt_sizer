import sys
import tkinter as tk
from tkinter import font as tkfont

import customtkinter as ctk

# CustomTkinter asks Tk for "Roboto" by default on Linux. Tk can only honour a
# family name when it was built against Xft/fontconfig — the standalone CPython
# builds uv downloads are not, so every request silently degrades to the X11
# core bitmap font "fixed": monospaced, unscalable, blocky. Pick a family Tk
# will actually render and make it the CustomTkinter default.

# First match wins. The UI was designed against Roboto, so metrically similar
# faces come first; the tail is what a bare Linux desktop is likely to have.
PREFERRED_FAMILIES = (
    "Roboto",
    "Inter",
    "Noto Sans",
    "Open Sans",
    "Lato",
    "Ubuntu",
    "Cantarell",
    "DejaVu Sans",
    "Liberation Sans",
    "FreeSans",
)

_NO_SCALABLE_FONTS = """\
stt-sizer: Tk cannot render any scalable font, so the UI will fall back to the
blocky X11 bitmap font "fixed". This Python's Tk was built without Xft support
(the standalone interpreters uv downloads are). Rebuild against a system Python
whose Tk has Xft:

    uv sync -p /usr/bin/python3
"""


def _renders(family: str) -> bool:
    """True when Tk draws `family` itself instead of substituting a fallback."""
    try:
        actual = tkfont.Font(family=family, size=12).actual("family")
    except tk.TclError:
        return False
    return actual.casefold() == family.casefold()


def resolve_ui_family(root: tk.Misc) -> str | None:
    """Return the first preferred family Tk can actually render, else None."""
    available = {name.casefold() for name in tkfont.families(root)}
    for family in PREFERRED_FAMILIES:
        if family.casefold() in available and _renders(family):
            return family
    return None


def configure_fonts(root: tk.Misc) -> str | None:
    """Point CustomTkinter's default font family at a family Tk can render."""
    family = resolve_ui_family(root)
    if family is None:
        print(_NO_SCALABLE_FONTS, file=sys.stderr)
        return None
    ctk.ThemeManager.theme["CTkFont"]["family"] = family
    return family
