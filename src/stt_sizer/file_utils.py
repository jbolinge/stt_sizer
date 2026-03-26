import shutil
import subprocess
import tkinter.filedialog as filedialog


def ask_directory(title: str = "Select Export Folder") -> str | None:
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
