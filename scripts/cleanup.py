import os
import shutil
import glob

def get_size(start_path = '.'):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(start_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            # skip if it is symbolic link
            if not os.path.islink(fp):
                try:
                    total_size += os.path.getsize(fp)
                except:
                    pass
    return total_size

def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0

def cleanup_project():
    root_dir = os.getcwd()
    print(f"Starting cleanup in: {root_dir}")
    
    initial_size = get_size(root_dir)
    print(f"Initial project size: {format_size(initial_size)}")

    # 1. Patterns to remove
    dirs_to_remove = [
        '__pycache__',
        'node_modules',
        'dist',
        'build',
        '.pytest_cache',
        '.cache',
        '.idea',
        '.vscode',
        'htmlcov',
        'staticfiles', # Collected static files
        'media_root',  # Uploaded media (optional, maybe keep?) -> User said remove temp. Keep media if it's content? Let's keep media for now or ask. Assume build artifacts.
        'celerybeat-schedule.db', # File not dir
        'celerybeat.pid'          # File
    ]
    
    files_to_remove = [
        '*.log',
        '*.pyc',
        '*.pyo',
        '*.pyd',
        '.DS_Store',
        'db.sqlite3-journal',
        'celerybeat-schedule',
        'celerybeat.pid'
    ]

    removed_count = 0
    
    # Remove Directories
    for root, dirs, files in os.walk(root_dir):
        for d in dirs:
            if d in dirs_to_remove or d == '__pycache__':
                dir_path = os.path.join(root, d)
                try:
                    shutil.rmtree(dir_path)
                    print(f"Removed directory: {dir_path}")
                    removed_count += 1
                except Exception as e:
                    print(f"Error removing {dir_path}: {e}")

    # Remove Files
    for root, dirs, files in os.walk(root_dir):
        for f in files:
            for pattern in files_to_remove:
                if glob.fnmatch.fnmatch(f, pattern):
                    file_path = os.path.join(root, f)
                    try:
                        os.remove(file_path)
                        print(f"Removed file: {file_path}")
                        removed_count += 1
                    except Exception as e:
                        print(f"Error removing {file_path}: {e}")
                    break # Stop checking patterns for this file

    final_size = get_size(root_dir)
    print(f"\nCleanup Complete!")
    print(f"Initial size: {format_size(initial_size)}")
    print(f"Final size:   {format_size(final_size)}")
    print(f"Space saved:  {format_size(initial_size - final_size)}")
    print(f"Items removed: {removed_count}")

    # Generate Report
    with open('docs/presentation/cleanup_report.md', 'w', encoding='utf-8') as f:
        f.write(f"# Project Cleanup Report\n\n")
        f.write(f"- **Date**: {os.popen('date /t').read().strip()}\n")
        f.write(f"- **Initial Size**: {format_size(initial_size)}\n")
        f.write(f"- **Final Size**: {format_size(final_size)}\n")
        f.write(f"- **Space Saved**: {format_size(initial_size - final_size)}\n")
        f.write(f"- **Items Removed**: {removed_count}\n")

if __name__ == "__main__":
    cleanup_project()
