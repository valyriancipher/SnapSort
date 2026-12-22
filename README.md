# SnapSort

Clean up messy `Downloads` or `Desktop` folders in one click—or let Auto-Watch keep them spotless in the background. **Zero external dependencies.**

Built by **Valyriancipher**.

## Features
- **Smart Categories**: Automatically sorts Images, PDFs, Documents, Spreadsheets & Slides, Videos, Audio, Archives, Installers, Code, and Others.
- **Dry-Run Preview**: See every planned move before touching a single file.
- **One-Click Full Undo**: Persists move history locally so you can restore files cleanly even after restarting the app.
- **Auto-Watch Mode**: Automatically organizes new downloads every 3 seconds while safely skipping incomplete `.crdownload` / `.part` / `.tmp` files.
- **Safe Collisions**: Never overwrites existing files—automatically appends `(1)`, `(2)`, etc.

## Quick Start
```bash
python snapsort.py
```

## Build Standalone Windows `.exe`
```bat
pip install pyinstaller
build_exe.bat
```

## License
MIT License — see `LICENSE`.
