import os
import re

def extract_files(md_file_path, output_dir):
    with open(md_file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    current_file = None
    in_code_block = False
    code_content = []
    
    for line in lines:
        if line.startswith('#') and not in_code_block:
            header = re.sub(r'^#+\s*', '', line)
            header = header.replace('`', '')
            words = header.split()
            if words:
                potential_file = words[0].strip()
                if ('/' in potential_file or '.' in potential_file) and not potential_file.endswith('/'):
                    if not potential_file.startswith('['):
                        current_file = potential_file
            continue
            
        if line.startswith('```') and current_file:
            if not in_code_block:
                in_code_block = True
                code_content = []
            else:
                in_code_block = False
                full_path = os.path.normpath(os.path.join(output_dir, current_file))
                # Protect against writing outside output_dir
                if not full_path.startswith(os.path.normpath(output_dir)):
                    print(f"Skipping {current_file} as it resolves outside output dir")
                    continue
                os.makedirs(os.path.dirname(full_path), exist_ok=True)
                # If file already exists, it might be appending or overwriting, we will overwrite or append? 
                # Let's overwrite but log if it's already there
                if os.path.exists(full_path):
                    print(f"Warning: Overwriting {full_path}")
                with open(full_path, 'w', encoding='utf-8') as out:
                    out.write('\n'.join(code_content))
                print(f"Extracted {full_path}")
                current_file = None
            continue
            
        if in_code_block:
            code_content.append(line)

if __name__ == '__main__':
    backend_md = "e:\\Analyzer\\New Version Claude\\الساعة المهمة — Backend (FastAPI)-20260711223026.md"
    frontend_md = "e:\\Analyzer\\New Version Claude\\الساعة المهمة — Frontend (React + Vite)-20260711223101.md"
    
    extract_files(backend_md, "e:\\Analyzer\\New Version Claude\\backend")
    extract_files(frontend_md, "e:\\Analyzer\\New Version Claude\\frontend")
