
import os
import sys
import fnmatch
from dataclasses import dataclass, field
from typing import Sequence, List, Optional, Callable

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
    TK_AVAILABLE = True
except Exception:
    TK_AVAILABLE = False

DEFAULT_IGNORES = [
    ".git", ".hg", ".svn", ".idea", "__pycache__", ".DS_Store",
    "node_modules", "dist", "build", ".next", ".turbo", ".cache",
    ".venv", "venv", ".pytest_cache"
]

@dataclass
class ScanOptions:
    ignores: Sequence[str] = field(default_factory=lambda: DEFAULT_IGNORES)
    dirs_first: bool = True
    case_insensitive_sort: bool = True
    show_trailing_slash_for_dirs: bool = True

def _should_ignore(name: str, ignore_rules: Sequence[str]) -> bool:
    for pat in ignore_rules:
        if name == pat or fnmatch.fnmatch(name, pat):
            return True
    return False

def _sorted_entries(entries: List[os.DirEntry], keyfunc: Callable[[str], str], dirs_first: bool) -> List[os.DirEntry]:
    dirs = [e for e in entries if e.is_dir(follow_symlinks=False)]
    files = [e for e in entries if not e.is_dir(follow_symlinks=False)]
    dirs.sort(key=lambda e: keyfunc(e.name))
    files.sort(key=lambda e: keyfunc(e.name))
    return (dirs + files) if dirs_first else (dirs + files)

def build_tree(root_dir: str, options: Optional[ScanOptions] = None) -> str:
    options = options or ScanOptions()
    root_dir = os.path.abspath(root_dir)
    root_name = os.path.basename(root_dir.rstrip(os.sep)) or root_dir

    lines: List[str] = [f"{root_name}/"]

    def keyfunc(s: str) -> str:
        return s.lower() if options.case_insensitive_sort else s

    def walk(dir_path: str, prefix: str) -> None:
        try:
            with os.scandir(dir_path) as it:
                entries = [e for e in it if not _should_ignore(e.name, options.ignores)]
        except PermissionError:
            lines.append(prefix + "└── [permission denied]")
            return

        entries = _sorted_entries(entries, keyfunc, options.dirs_first)
        count = len(entries)

        for idx, entry in enumerate(entries):
            is_last = (idx == count - 1)
            connector = "└── " if is_last else "├── "

            if entry.is_dir(follow_symlinks=False):
                name = entry.name + ("/" if options.show_trailing_slash_for_dirs else "")
                lines.append(prefix + connector + name)
                new_prefix = prefix + ("    " if is_last else "│   ")
                walk(entry.path, new_prefix)
            else:
                lines.append(prefix + connector + entry.name)

    walk(root_dir, prefix="")
    return "\n".join(lines)

def run_cli(argv: Sequence[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Print an aligned project tree (directories first, files after).")
    parser.add_argument("path", nargs="?", default=".", help="Root directory to scan")
    parser.add_argument("-o", "--output", help="Write to file instead of stdout")
    parser.add_argument("--no-dirs-first", action="store_true", help="Do not list directories before files")
    parser.add_argument("--ignore", action="append", default=[], help="Add ignore pattern (can be used multiple times)")
    args = parser.parse_args(argv)

    options = ScanOptions(
        ignores=DEFAULT_IGNORES + list(args.ignore),
        dirs_first=not args.no_dirs_first,
    )
    tree = build_tree(args.path, options)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(tree)
        print(f"Wrote tree to {args.output}")
    else:
        print(tree)
    return 0

class ScannerGUI:
    def __init__(self, master):
        self.master = master
        self.master.title("Project Scanner")
        self.master.geometry("900x700")

        top = tk.Frame(master)
        top.pack(fill=tk.X, padx=10, pady=(10, 6))
        tk.Label(top, text="Project root:").pack(side=tk.LEFT)
        self.path_var = tk.StringVar(value=os.getcwd())
        self.path_entry = tk.Entry(top, textvariable=self.path_var)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        tk.Button(top, text="Browse", command=self.browse).pack(side=tk.LEFT)

        opt = tk.Frame(master)
        opt.pack(fill=tk.X, padx=10, pady=6)
        self.dirs_first_var = tk.BooleanVar(value=True)
        tk.Checkbutton(opt, text="List directories first", variable=self.dirs_first_var).pack(side=tk.LEFT)
        tk.Label(opt, text="Ignore (comma-separated):").pack(side=tk.LEFT, padx=(12, 4))
        self.ignore_var = tk.StringVar(value=",".join(DEFAULT_IGNORES))
        self.ignore_entry = tk.Entry(opt, textvariable=self.ignore_var)
        self.ignore_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        btns = tk.Frame(master)
        btns.pack(fill=tk.X, padx=10, pady=6)
        tk.Button(btns, text="Scan", command=self.scan).pack(side=tk.LEFT)
        tk.Button(btns, text="Copy to Clipboard", command=self.copy).pack(side=tk.LEFT, padx=8)
        tk.Button(btns, text="Save to File", command=self.save).pack(side=tk.LEFT)

        self.text = tk.Text(master, wrap="none", font=("Consolas", 10))
        self.text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6, 10))

        yscroll = tk.Scrollbar(self.text, orient=tk.VERTICAL, command=self.text.yview)
        yscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.configure(yscrollcommand=yscroll.set)

        xscroll = tk.Scrollbar(master, orient=tk.HORIZONTAL, command=self.text.xview)
        xscroll.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.text.configure(xscrollcommand=xscroll.set)

        self.scan()

    def browse(self):
        path = filedialog.askdirectory(initialdir=self.path_var.get() or os.getcwd())
        if path:
            self.path_var.set(path)

    def _options(self) -> ScanOptions:
        ignores = [s.strip() for s in self.ignore_var.get().split(",") if s.strip()]
        return ScanOptions(ignores=ignores, dirs_first=self.dirs_first_var.get())

    def scan(self):
        path = self.path_var.get().strip() or "."
        try:
            tree = build_tree(path, self._options())
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", tree)

    def copy(self):
        data = self.text.get("1.0", tk.END)
        self.master.clipboard_clear()
        self.master.clipboard_append(data)
        messagebox.showinfo("Copied", "Tree copied to clipboard.")

    def save(self):
        data = self.text.get("1.0", tk.END)
        out = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Save Project Tree"
        )
        if not out:
            return
        try:
            with open(out, "w", encoding="utf-8") as f:
                f.write(data)
            messagebox.showinfo("Saved", f"Saved to:\\n{out}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

def main():
    if len(sys.argv) > 1 or not TK_AVAILABLE:
        sys.exit(run_cli(sys.argv[1:]))
    else:
        root = tk.Tk()
        ScannerGUI(root)
        root.mainloop()

if __name__ == "__main__":
    main()
