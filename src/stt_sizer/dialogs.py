import customtkinter as ctk

from .theme import BG_POPUP, RED, TEAL, TEAL_DIM, TEXT_PRIMARY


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


def show_info(parent, title: str, message: str):
    MessageDialog(parent, title, message, is_error=False)


def show_error(parent, title: str, message: str):
    MessageDialog(parent, title, message, is_error=True)
