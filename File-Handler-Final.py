import os
import sys
import fnmatch
from dataclasses import dataclass, field
from typing import Sequence, List, Optional
from shutil import move
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

@dataclass
class ScanOptions:
    ignores: Sequence[str] = field(default_factory=list)
    text_extensions: Sequence[str] = field(default_factory=lambda: ['.txt', '.log', '.csv', '.js', '.jsx', '.ts', '.tsx', '.py', '.java', '.c', '.cpp', '.h', '.html', '.css', '.json', '.xml', '.md'])

def _should_ignore(name: str, ignore_rules: Sequence[str]) -> bool:
    """Checks if a file or directory name should be ignored."""
    for pat in ignore_rules:
        if name == pat or fnmatch.fnmatch(name, pat):
            return True
    return False

def _is_text_file(filename: str, options: ScanOptions) -> bool:
    """Checks if a file has a recognized text-based extension."""
    _, ext = os.path.splitext(filename.lower())
    return ext in options.text_extensions

def get_all_files(root_dir: str, options: Optional[ScanOptions] = None) -> List[str]:
    """Recursively gets all file paths from a given directory, respecting ignore rules."""
    options = options or ScanOptions()
    all_files = []
    
    for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=False):
        dirnames[:] = [d for d in dirnames if not _should_ignore(d, options.ignores)]
        
        for filename in filenames:
            if not _should_ignore(filename, options.ignores):
                full_path = os.path.join(dirpath, filename)
                all_files.append(full_path)
    return all_files

def move_files_to_folder(source_dir: str, dest_dir: str, progress_callback: Optional[callable] = None) -> str:
    """Moves all files from a source directory to a single destination directory."""
    if not os.path.exists(source_dir):
        return f"Error: Source directory not found at {source_dir}"
    
    os.makedirs(dest_dir, exist_ok=True)
    
    files_to_move = get_all_files(source_dir)
    total_files = len(files_to_move)
    moved_count = 0
    errors = []

    if not files_to_move:
        return "No files found to move."
        
    for i, file_path in enumerate(files_to_move):
        file_name = os.path.basename(file_path)
        new_file_path = os.path.join(dest_dir, file_name)
        
        if os.path.exists(new_file_path):
            errors.append(f"Warning: File with the same name already exists: {file_name}. Skipping.")
            continue
            
        try:
            move(file_path, new_file_path)
            moved_count += 1
        except Exception as e:
            errors.append(f"Error moving file {file_name}: {e}")
        
        if progress_callback:
            progress_callback(i + 1, total_files)

    summary = f"Successfully moved {moved_count} files to {dest_dir}"
    if errors:
        summary += "\n\nIssues found:\n" + "\n".join(errors)
    return summary

def combine_file_contents(source_dir: str, output_file: str, progress_callback: Optional[callable] = None) -> str:
    """
    Combines the content of all text-based files from a source directory
    into a single output file, ignoring non-text files.
    """
    if not os.path.exists(source_dir):
        return f"Error: Source directory not found at {source_dir}"

    scan_options = ScanOptions()
    all_files = get_all_files(source_dir)
    
    files_to_combine = [f for f in all_files if _is_text_file(f, scan_options)]
    ignored_files = [f for f in all_files if not _is_text_file(f, scan_options)]
    
    total_files = len(files_to_combine)
    combined_content = ""
    errors = []
    
    if not files_to_combine:
        return "No text-based files found to combine."

    for i, file_path in enumerate(files_to_combine):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                relative_path = os.path.relpath(file_path, source_dir)
                combined_content += f"\n\n/* --- Start of file: {relative_path} --- */\n"
                combined_content += content
                combined_content += f"\n/* --- End of file: {relative_path} --- */\n"
        except Exception as e:
            errors.append(f"Error reading file {file_path}: {e}")
        
        if progress_callback:
            progress_callback(i + 1, total_files)
            
    try:
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(combined_content.strip())
    except Exception as e:
        return f"Error writing to output file {output_file}: {e}"
        
    summary = f"Successfully combined contents from {len(files_to_combine)} files into {output_file}"
    if errors:
        summary += "\n\nIssues found (unreadable files):\n" + "\n".join(errors)
    if ignored_files:
        summary += f"\n\nIgnored {len(ignored_files)} non-text files based on their extension."
    return summary

class FileUtilityGUI:
    def __init__(self, master):
        self.master = master
        self.master.title("File Management Utility")
        self.master.geometry("800x600")

        self.root_path_var = tk.StringVar(value=os.getcwd())
        self.dest_path_var = tk.StringVar(value=os.path.join(os.getcwd(), "consolidated_files"))
        self.output_file_var = tk.StringVar(value=os.path.join(os.getcwd(), "combined_code.txt"))

        notebook = ttk.Notebook(master)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        move_files_tab = tk.Frame(notebook)
        combine_code_tab = tk.Frame(notebook)
        
        notebook.add(move_files_tab, text="Move Files")
        notebook.add(combine_code_tab, text="Combine Code")

        self._build_tab(move_files_tab, "move")
        self._build_tab(combine_code_tab, "combine")

    def _build_tab(self, tab, mode):
        # Frame for path selection
        path_frame = tk.Frame(tab)
        path_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(path_frame, text="Source Folder:").pack(side=tk.LEFT)
        entry = tk.Entry(path_frame, textvariable=self.root_path_var)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(path_frame, text="Browse", command=self._browse_source).pack(side=tk.LEFT)

        if mode == "move":
            tk.Label(path_frame, text="Destination Folder:").pack(side=tk.LEFT)
            dest_entry = tk.Entry(path_frame, textvariable=self.dest_path_var)
            dest_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            tk.Button(path_frame, text="Browse", command=self._browse_destination).pack(side=tk.LEFT)
            action_btn = tk.Button(tab, text="Move Files", command=self._move_files_action)
        else: # mode == "combine"
            tk.Label(path_frame, text="Output File:").pack(side=tk.LEFT)
            output_entry = tk.Entry(path_frame, textvariable=self.output_file_var)
            output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            tk.Button(path_frame, text="Browse", command=self._browse_output_file).pack(side=tk.LEFT)
            action_btn = tk.Button(tab, text="Combine Code", command=self._combine_code_action)
        
        action_btn.pack(pady=10)
        
        # Progress bar
        progress_frame = tk.Frame(tab)
        progress_frame.pack(fill=tk.X, padx=10, pady=5)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, orient="horizontal", length=400, mode="determinate", variable=self.progress_var)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.progress_label = tk.Label(progress_frame, text="0%")
        self.progress_label.pack(side=tk.RIGHT, padx=5)

        # Status text box
        self.status_text = tk.Text(tab, height=15, wrap="word")
        self.status_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    def _browse_source(self):
        path = filedialog.askdirectory(initialdir=self.root_path_var.get() or os.getcwd())
        if path:
            self.root_path_var.set(path)

    def _browse_destination(self):
        path = filedialog.askdirectory(initialdir=self.dest_path_var.get() or os.getcwd())
        if path:
            self.dest_path_var.set(path)

    def _browse_output_file(self):
        path = filedialog.asksaveasfilename(
            initialdir=os.path.dirname(self.output_file_var.get()),
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if path:
            self.output_file_var.set(path)

    def _update_progress(self, current, total):
        self.progress_var.set(100 * (current / total))
        self.progress_label.config(text=f"{int(self.progress_var.get())}%")
        self.master.update_idletasks() # Force GUI update

    def _move_files_action(self):
        source_dir = self.root_path_var.get()
        dest_dir = self.dest_path_var.get()
        
        self.status_text.delete("1.0", tk.END)
        self.status_text.insert("1.0", "Starting file move operation...")
        self.progress_var.set(0)
        
        result = move_files_to_folder(source_dir, dest_dir, self._update_progress)
        
        self.status_text.insert(tk.END, f"\n\n{result}")
        messagebox.showinfo("Operation Complete", "File move operation finished.")

    def _combine_code_action(self):
        source_dir = self.root_path_var.get()
        output_file = self.output_file_var.get()
        
        self.status_text.delete("1.0", tk.END)
        self.status_text.insert("1.0", "Starting code combination operation...")
        self.progress_var.set(0)
        
        result = combine_file_contents(source_dir, output_file, self._update_progress)
        
        self.status_text.insert(tk.END, f"\n\n{result}")
        messagebox.showinfo("Operation Complete", "Code combination operation finished.")

def main():
    root = tk.Tk()
    FileUtilityGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()