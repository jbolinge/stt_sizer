import customtkinter as ctk

from .app import SizerApp


def main():
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    app = SizerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
