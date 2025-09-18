import os
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
from zipfile import ZipFile


def generate_tree(path, ignore_list):
    """Generate a tree string representation of all files/folders, ignoring some."""
    output_lines = []

    def recurse(current_path, indent=""):
        entries = sorted(os.listdir(current_path))
        for idx, entry in enumerate(entries):
            if entry in ignore_list:
                continue

            entry_path = os.path.join(current_path, entry)
            connector = "└── " if idx == len(entries) - 1 else "├── "
            if os.path.isdir(entry_path):
                output_lines.append(f"{indent}{connector}{entry}/")
                recurse(entry_path, indent + ("    " if idx == len(entries) - 1 else "│   "))
            else:
                output_lines.append(f"{indent}{connector}{entry}")

    base_name = os.path.basename(path.rstrip(os.sep))
    output_lines.append(f"{base_name}/")
    recurse(path)
    return "\n".join(output_lines)


def select_path():
    folder = filedialog.askdirectory()
    if folder:
        path_entry.delete(0, tk.END)
        path_entry.insert(0, folder)


def generate_output():
    base_path = path_entry.get().strip()
    if not base_path:
        messagebox.showerror("Error", "Please select a base path")
        return

    ignore_text = ignore_entry.get().strip()
    ignore_list = [item.strip() for item in ignore_text.split(",") if item.strip()]

    tree_output = generate_tree(base_path, ignore_list)
    output_box.delete(1.0, tk.END)
    output_box.insert(tk.END, tree_output)
    messagebox.showinfo("Success", "File tree generated!")


def copy_to_clipboard():
    root.clipboard_clear()
    root.clipboard_append(output_box.get(1.0, tk.END))
    root.update()
    messagebox.showinfo("Copied", "Output copied to clipboard!")


def download_zip():
    base_path = path_entry.get().strip()
    if not base_path:
        messagebox.showerror("Error", "Please select a base path")
        return

    ignore_text = ignore_entry.get().strip()
    ignore_list = [item.strip() for item in ignore_text.split(",") if item.strip()]

    zip_filename = filedialog.asksaveasfilename(
        defaultextension=".zip", filetypes=[("Zip files", "*.zip")]
    )
    if zip_filename:
        with ZipFile(zip_filename, "w") as zipf:
            for foldername, dirnames, filenames in os.walk(base_path):
                # filter ignored directories
                dirnames[:] = [d for d in dirnames if d not in ignore_list]
                for filename in filenames:
                    if filename in ignore_list:
                        continue
                    filepath = os.path.join(foldername, filename)
                    arcname = os.path.relpath(filepath, os.path.dirname(base_path))
                    zipf.write(filepath, arcname)
        messagebox.showinfo("Downloaded", f"Zip saved as {zip_filename}")


# ----------------- UI -----------------
root = tk.Tk()
root.title("Folder Tree Generator")
root.geometry("850x650")

# Folder selection
frame = tk.Frame(root)
frame.pack(pady=5)

path_label = tk.Label(frame, text="Base Path:")
path_label.pack(side=tk.LEFT, padx=5)

path_entry = tk.Entry(frame, width=50)
path_entry.pack(side=tk.LEFT, padx=5)

browse_btn = tk.Button(frame, text="Browse", command=select_path)
browse_btn.pack(side=tk.LEFT, padx=5)

# Ignore box
ignore_label = tk.Label(root, text="Ignore (comma-separated):")
ignore_label.pack(anchor="w", padx=10)

ignore_entry = tk.Entry(root, width=80)
ignore_entry.pack(padx=10, pady=5)
ignore_entry.insert(0, "node_modules,__pycache__,.git,.idea,.vscode")

# Generate button
generate_btn = tk.Button(root, text="Generate Tree", command=generate_output, bg="green", fg="white")
generate_btn.pack(pady=5)

# Output textbox
output_box = ScrolledText(root, width=100, height=25)
output_box.pack(padx=10, pady=10)

# Action buttons
button_frame = tk.Frame(root)
button_frame.pack()

copy_btn = tk.Button(button_frame, text="Copy Output", command=copy_to_clipboard)
copy_btn.pack(side=tk.LEFT, padx=10)

download_btn = tk.Button(button_frame, text="Download Zip", command=download_zip)
download_btn.pack(side=tk.LEFT, padx=10)

root.mainloop()
