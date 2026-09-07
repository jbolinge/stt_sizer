"""Font resolution and dark-theme entry styling (skip without display)."""

import os
import tkinter as tk

import pytest

from stt_sizer.fonts import PREFERRED_FAMILIES, resolve_ui_family
from stt_sizer.theme import SELECT_BG, SELECT_FG

HAS_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))

# What Tk reports when it cannot honour a family name at all.
BITMAP_FALLBACK = "fixed"


@pytest.mark.skipif(not HAS_DISPLAY, reason="No display available")
class TestResolveUiFamily:
    @pytest.fixture(autouse=True)
    def root(self):
        root = tk.Tk()
        root.withdraw()
        yield root
        root.destroy()

    def test_returns_a_preferred_family(self, root):
        family = resolve_ui_family(root)
        assert family in PREFERRED_FAMILIES

    def test_family_is_not_the_bitmap_fallback(self, root):
        assert resolve_ui_family(root) != BITMAP_FALLBACK

    def test_family_is_proportional(self, root):
        """A monospaced result means Tk substituted a bitmap font."""
        font = tk.font.Font(family=resolve_ui_family(root), size=16)
        assert font.measure("i") != font.measure("W")


@pytest.mark.skipif(not HAS_DISPLAY, reason="No display available")
class TestAppFontsAndEntries:
    @pytest.fixture(autouse=True)
    def setup_app(self):
        import customtkinter as ctk

        ctk.set_appearance_mode("dark")
        from stt_sizer.app import SizerApp

        self.app = SizerApp()
        yield
        self.app.destroy()

    def _tk_entries(self, widget):
        found = []
        for child in widget.winfo_children():
            if isinstance(child, tk.Entry):
                found.append(child)
            found.extend(self._tk_entries(child))
        return found

    def test_ctk_default_family_is_resolvable(self):
        import customtkinter as ctk

        family = ctk.ThemeManager.theme["CTkFont"]["family"]
        assert ctk.CTkFont(size=16).actual("family") == family

    def test_labels_do_not_fall_back_to_bitmap_font(self):
        import customtkinter as ctk

        assert ctk.CTkFont(size=18).actual("family").lower() != BITMAP_FALLBACK

    def test_every_entry_uses_the_dark_selection_colors(self):
        entries = self._tk_entries(self.app)
        assert entries, "expected the app to contain entry widgets"
        for entry in entries:
            assert str(entry.cget("selectbackground")).lower() == SELECT_BG
            assert str(entry.cget("selectforeground")).lower() == SELECT_FG

    def test_every_entry_has_a_thin_caret(self):
        for entry in self._tk_entries(self.app):
            assert int(entry.cget("insertwidth")) == 2
