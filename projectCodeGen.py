import os
import argparse

def consolidate_project(root_path, ignore_folders_str, output_file_path):
    """
    Consolidates all files in a project directory into a single output file,
    ignoring specified folders.

    Args:
        root_path (str): The path to the root directory of the project.
        ignore_folders_str (str): A comma-separated string of folder names to ignore.
        output_file_path (str): The path to the output file.
    """
    if not os.path.isdir(root_path):
        print(f"Error: The path '{root_path}' does not exist or is not a directory.")
        return

    ignore_folders = {folder.strip() for folder in ignore_folders_str.split(',') if folder.strip()}
    
    with open(output_file_path, "w", encoding="utf-8") as output_file:
        for dirpath, dirnames, filenames in os.walk(root_path):
            # In-place modification of dirnames to prevent os.walk from entering ignored directories
            dirnames[:] = [d for d in dirnames if d not in ignore_folders]

            # Process files in the current directory
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                
                # Exclude the output file itself to prevent recursion
                if os.path.normpath(file_path) == os.path.normpath(output_file_path):
                    continue

                try:
                    with open(file_path, 'r', encoding='utf-8') as input_file:
                        content = input_file.read()
                        relative_path = os.path.relpath(file_path, root_path)
                        
                        # Write the header with the full relative path
                        header = f"File: {relative_path}\n"
                        header += "=" * len(header) + "\n\n"
                        output_file.write(header)
                        output_file.write(content)
                        output_file.write("\n\n" + "-"*50 + "\n\n") # Separator between files
                        
                    print(f"Processed: {relative_path}")
                except Exception as e:
                    print(f"Could not read file {file_path}. Skipping. Error: {e}")
    
    print(f"\nConsolidation complete. Output saved to '{output_file_path}'.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Consolidate all project files into a single file.")
    parser.add_argument("project_path", help="The path to the project's root directory.")
    parser.add_argument("--ignore", default="node_modules,.git,cache,__pycache__",
                        help="Comma-separated list of folder names to ignore (e.g., node_modules,.git).")
    parser.add_argument("--output", default="consolidated_project.txt",
                        help="The name of the output file (e.g., consolidated_project.txt).")

    args = parser.parse_args()

    consolidate_project(args.project_path, args.ignore, args.output)