"""SnapSort — Auto Downloads & Desktop Organizer by Valyriancipher.

Zero external dependencies. Scans messy folders, previews moves, sorts files
into clean categories without overwriting existing files, supports one-click
undo with persistent history, and includes an optional Auto-Watch mode.
"""

from __future__ import annotations

import json
import shutil
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_TITLE = "SnapSort — Auto File Organizer"
HISTORY_FILE = ".snapsort_history.json"
TEMP_EXTENSIONS = {".crdownload", ".part", ".tmp", ".download", ".opdownload"}

CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".ico", ".heic", ".tiff"},
    "PDFs": {".pdf"},
    "Documents": {".doc", ".docx", ".txt", ".rtf", ".odt", ".md", ".epub", ".pages"},
    "Spreadsheets & Slides": {".xls", ".xlsx", ".csv", ".ods", ".ppt", ".pptx", ".odp"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".m4v"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"},
    "Installers": {".exe", ".msi", ".msix", ".bat", ".cmd", ".apk", ".dmg", ".deb"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".xml", ".yml", ".yaml", ".java", ".c", ".cpp", ".cs", ".go", ".rs", ".sql", ".sh"},
}


def classify_file(path: Path, enabled_categories: set[str] | None = None) -> str | None:
    ext = path.suffix.lower()
    if ext in TEMP_EXTENSIONS or path.name == HISTORY_FILE:
        return None
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            if enabled_categories is None or cat in enabled_categories:
                return cat
            return None
    if enabled_categories is None or "Others" in enabled_categories:
        return "Others"
    return None


def unique_destination(dest_dir: Path, filename: str) -> Path:
    candidate = dest_dir / filename
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while True:
        alt = dest_dir / f"{stem} ({counter}){suffix}"
        if not alt.exists():
            return alt
        counter += 1


def plan_moves(folder: Path, enabled_categories: set[str] | None = None) -> list[tuple[Path, Path, str]]:
    if not folder.exists() or not folder.is_dir():
        return []
    moves: list[tuple[Path, Path, str]] = []
    for entry in sorted(folder.iterdir()):
        if not entry.is_file():
            continue
        cat = classify_file(entry, enabled_categories)
        if not cat:
            continue
        dest = unique_destination(folder / cat, entry.name)
        moves.append((entry, dest, cat))
    return moves


def execute_moves(folder: Path, moves: list[tuple[Path, Path, str]]) -> list[dict[str, str]]:
    batch: list[dict[str, str]] = []
    for src, dest, cat in moves:
        if not src.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        final_dest = unique_destination(dest.parent, src.name)
        shutil.move(str(src), str(final_dest))
        batch.append({"src": str(src), "dst": str(final_dest), "category": cat})

    if batch:
        hist_path = folder / HISTORY_FILE
        history = load_history(folder)
        history.append({"timestamp": datetime.now().isoformat(timespec="seconds"), "moves": batch})
        hist_path.write_text(json.dumps(history[-25:], indent=2), encoding="utf-8")
    return batch


def load_history(folder: Path) -> list[dict]:
    hist_path = folder / HISTORY_FILE
    if not hist_path.exists():
        return []
    try:
        return json.loads(hist_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []


def undo_last_batch(folder: Path) -> int:
    history = load_history(folder)
    if not history:
        return 0
    last = history.pop()
    restored = 0
    for item in reversed(last.get("moves", [])):
        dst = Path(item["dst"])
        src = Path(item["src"])
        if dst.exists():
            target = unique_destination(src.parent, src.name) if src.exists() else src
            shutil.move(str(dst), str(target))
            restored += 1
            # Clean up empty category folder
            try:
                if dst.parent != folder and not any(dst.parent.iterdir()):
                    dst.parent.rmdir()
            except OSError:
                pass
    (folder / HISTORY_FILE).write_text(json.dumps(history, indent=2), encoding="utf-8")
    return restored


class SnapSortApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("900x600")
        self.root.configure(bg="#0f1117")

        self.target_folder = Path.home() / "Downloads"
        self.watching = False
        self.cat_vars: dict[str, tk.BooleanVar] = {}
        self.current_plan: list[tuple[Path, Path, str]] = []

        self._build_ui()
        self._refresh_preview()

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0f1117")
        style.configure("Card.TFrame", background="#181c26")
        style.configure("TLabel", background="#0f1117", foreground="#f1f5f9", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#181c26", foreground="#f1f5f9", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#0f1117", foreground="#f8fafc", font=("Segoe UI", 16, "bold"))
        style.configure("Accent.TButton", background="#10b981", foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=6)
        style.map("Accent.TButton", background=[("active", "#34d399")])
        style.configure("Treeview", background="#0f1117", foreground="#f1f5f9", fieldbackground="#0f1117", rowheight=26)
        style.configure("Treeview.Heading", background="#1e293b", foreground="#e2e8f0", font=("Segoe UI", 9, "bold"))

        top = ttk.Frame(self.root, padding=(18, 14))
        top.pack(fill="x")
        ttk.Label(top, text="SnapSort", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="Auto File Organizer with One-Click Undo · by Valyriancipher", foreground="#94a3b8").pack(side="left", padx=12)

        # Target bar
        bar = ttk.Frame(self.root, style="Card.TFrame", padding=12)
        bar.pack(fill="x", padx=18, pady=(0, 12))
        ttk.Label(bar, text="Folder:", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.folder_var = tk.StringVar(value=str(self.target_folder))
        tk.Entry(bar, textvariable=self.folder_var, bg="#0f1117", fg="#e2e8f0", relief="flat", font=("Consolas", 9), width=48).pack(side="left", padx=8, ipady=4, fill="x", expand=True)
        ttk.Button(bar, text="Downloads", command=lambda: self._set_folder(Path.home() / "Downloads")).pack(side="left", padx=3)
        ttk.Button(bar, text="Desktop", command=lambda: self._set_folder(Path.home() / "Desktop")).pack(side="left", padx=3)
        ttk.Button(bar, text="Browse...", command=self._browse_folder).pack(side="left", padx=3)

        body = ttk.Frame(self.root, padding=(18, 0, 18, 16))
        body.pack(fill="both", expand=True)

        # Left: Categories
        left = ttk.Frame(body, style="Card.TFrame", padding=12)
        left.pack(side="left", fill="y", padx=(0, 12))
        ttk.Label(left, text="Categories", style="Card.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))
        for cat in list(CATEGORIES.keys()) + ["Others"]:
            var = tk.BooleanVar(value=True)
            self.cat_vars[cat] = var
            tk.Checkbutton(
                left, text=cat, variable=var, command=self._refresh_preview,
                bg="#181c26", fg="#f1f5f9", selectcolor="#0f1117",
                activebackground="#181c26", activeforeground="#ffffff", font=("Segoe UI", 9)
            ).pack(anchor="w", pady=2)

        # Right: Preview table + actions
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        self.tree = ttk.Treeview(right, columns=("file", "category", "dest"), show="headings")
        self.tree.heading("file", text="File")
        self.tree.heading("category", text="Category")
        self.tree.heading("dest", text="Destination Folder")
        self.tree.column("file", width=250)
        self.tree.column("category", width=130)
        self.tree.column("dest", width=240)
        self.tree.pack(fill="both", expand=True)

        actions = ttk.Frame(right, padding=(0, 10, 0, 0))
        actions.pack(fill="x")
        ttk.Button(actions, text="Preview Scan", command=self._refresh_preview).pack(side="left")
        ttk.Button(actions, text="Sort Now", style="Accent.TButton", command=self._sort_now).pack(side="left", padx=8)
        ttk.Button(actions, text="Undo Last Sort", command=self._undo_last).pack(side="left")
        self.watch_btn = ttk.Button(actions, text="Start Auto-Watch", command=self._toggle_watch)
        self.watch_btn.pack(side="right")

        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(self.root, textvariable=self.status_var, foreground="#94a3b8", padding=(18, 0, 18, 10)).pack(anchor="w")

    def _enabled_categories(self) -> set[str]:
        return {k for k, v in self.cat_vars.items() if v.get()}

    def _set_folder(self, folder: Path) -> None:
        self.target_folder = folder
        self.folder_var.set(str(folder))
        self._refresh_preview()

    def _browse_folder(self) -> None:
        chosen = filedialog.askdirectory(initialdir=str(self.target_folder))
        if chosen:
            self._set_folder(Path(chosen))

    def _refresh_preview(self) -> None:
        self.target_folder = Path(self.folder_var.get().strip())
        self.current_plan = plan_moves(self.target_folder, self._enabled_categories())
        for item in self.tree.get_children():
            self.tree.delete(item)
        for src, dst, cat in self.current_plan:
            self.tree.insert("", "end", values=(src.name, cat, str(dst.parent.name) + "/"))
        self.status_var.set(f"{len(self.current_plan)} file(s) ready to sort in {self.target_folder}")

    def _sort_now(self) -> None:
        self._refresh_preview()
        if not self.current_plan:
            self.status_var.set("Nothing to sort — folder is already clean!")
            return
        moved = execute_moves(self.target_folder, self.current_plan)
        self._refresh_preview()
        self.status_var.set(f"Sorted {len(moved)} file(s)! You can click 'Undo Last Sort' anytime.")

    def _undo_last(self) -> None:
        restored = undo_last_batch(self.target_folder)
        self._refresh_preview()
        if restored:
            self.status_var.set(f"Restored {restored} file(s) back to {self.target_folder}.")
        else:
            messagebox.showinfo("SnapSort", "No sort history found for this folder.")

    def _toggle_watch(self) -> None:
        self.watching = not self.watching
        self.watch_btn.configure(text="Stop Auto-Watch" if self.watching else "Start Auto-Watch")
        if self.watching:
            self.status_var.set(f"Auto-Watch active on {self.target_folder} (checks every 3s)...")
            self._watch_tick()
        else:
            self.status_var.set("Auto-Watch stopped.")

    def _watch_tick(self) -> None:
        if not self.watching:
            return
        moves = plan_moves(self.target_folder, self._enabled_categories())
        if moves:
            moved = execute_moves(self.target_folder, moves)
            self._refresh_preview()
            self.status_var.set(f"Auto-Watch sorted {len(moved)} new file(s).")
        self.root.after(3000, self._watch_tick)


def main() -> None:
    root = tk.Tk()
    SnapSortApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
