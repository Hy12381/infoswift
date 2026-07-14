import os
import json

def analyze_directory(root_dir):
    stats = {'files': 0, 'dirs': 0, 'lines': 0, 'types': {}}
    tree = []
    
    exclude_dirs = {'.git', '__pycache__', 'venv', 'node_modules', 'static', 'media', '.idea', '.vscode'}
    exclude_exts = {'.pyc', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg', '.woff', '.woff2', '.ttf', '.eot', '.map', '.db', '.sqlite3'}

    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        level = root.replace(root_dir, '').count(os.sep)
        indent = ' ' * 4 * (level)
        tree.append(f'{indent}{os.path.basename(root)}/')
        stats['dirs'] += 1

        for f in files:
            ext = os.path.splitext(f)[1]
            if ext in exclude_exts:
                continue
                
            file_path = os.path.join(root, f)
            stats['files'] += 1
            stats['types'][ext] = stats['types'].get(ext, 0) + 1
            
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as fp:
                    lines = sum(1 for _ in fp)
                    stats['lines'] += lines
                    tree.append(f'{indent}    {f} ({lines} lines)')
            except:
                tree.append(f'{indent}    {f} (binary/error)')

    return tree, stats

if __name__ == "__main__":
    tree, stats = analyze_directory('.')
    print('Structure Analysis Complete')
    print(json.dumps(stats, indent=2))
    with open('project_structure.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(tree))
