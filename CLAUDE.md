# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Hedged STT Sizer — a desktop GUI for calculating position sizing for hedged STT (Short Strangle Theta) trades on SPX options. Built with CustomTkinter for a modern dark-themed UI.

## Commands

```bash
uv sync                    # Install/update dependencies
uv run stt-sizer           # Launch the application
uv run pytest -v           # Run all tests
uv run pytest tests/test_calculator.py  # Run a single test file
ruff check src/ tests/     # Lint
mypy src/                  # Type check
```

Use `uv` exclusively for package management — never pip.

## Architecture

- **`calculator.py`** — Pure computation layer. `SizerInputs`/`SizerOutputs` dataclasses and `calculate()` function. Also `DeltaRange` and `calculate_delta_ranges()` for delta classification. No UI dependencies.
- **`app.py`** — CustomTkinter GUI (`SizerApp` class). Handles inputs, real-time auto-recalculation, and export orchestration. Delegates to extracted widget modules.
- **`theme.py`** — Centralized color palette: hex constants for UI, RGB tuples (prefixed `PDF_`) for print-friendly PDF output.
- **`dialogs.py`** — `MessageDialog`, `show_info()`, `show_error()` — dark-themed message dialogs.
- **`date_picker.py`** — `CalendarPopup` and `DatePicker` widgets.
- **`file_utils.py`** — `ask_directory()` — cross-platform directory picker (zenity with tkinter fallback).
- **`pdf_export.py`** — PDF report generation via fpdf2. Imports colors from `theme.py`.
- **`json_export.py`** — JSON export with rounded financial values.
- **`main.py`** — Entry point. Sets dark mode appearance and launches `SizerApp`.

## Styling

The app uses a cohesive dark palette — teal (`#0f9b8e`) and red (`#dc5050`) accents on dark backgrounds (`#14142a`, `#1e1e36`). Do not use spreadsheet-style colors (yellow, tan). Maintain visual consistency when adding UI elements.
