import os
import re

directory = "backend/services"
for filename in os.listdir(directory):
    if filename.endswith(".py"):
        filepath = os.path.join(directory, filename)
        with open(filepath, 'r') as f:
            content = f.read()

        # Fix int/float/json/lower wrap
        # os.getenv("VAR", "DEFAULT") -> (os.getenv("VAR") or "DEFAULT")
        # only inside int(, float(, json.loads(
        
        # We can just do a regex substitution for os.getenv(..., ...) where the second arg is not empty, if it's used inside a function.
        # It's safer to just replace specific patterns.
        
        patterns = [
            (r'int\(\s*os\.getenv\(([\'"][A-Za-z_]+[\'"]),\s*([\'"].+?[\'"])\)\s*\)', r'int(os.getenv(\1) or \2)'),
            (r'float\(\s*os\.getenv\(([\'"][A-Za-z_]+[\'"]),\s*([\'"].+?[\'"])\)\s*\)', r'float(os.getenv(\1) or \2)'),
            (r'json\.loads\(\s*os\.getenv\(([\'"][A-Za-z_]+[\'"]),\s*([\'"].+?[\'"])\)\s*\)', r'json.loads(os.getenv(\1) or \2)'),
            (r'os\.getenv\(([\'"][A-Za-z_]+[\'"]),\s*([\'"].+?[\'"])\)\.lower\(\)', r'(os.getenv(\1) or \2).lower()'),
            # Also for currency.py logic if there is any other os.getenv casting
            (r'int\(\s*os\.getenv\(([\'"][A-Za-z_]+[\'"]),\s*([\'"].+?[\'"])\)\s*\)', r'int(os.getenv(\1) or \2)'),
        ]
        
        new_content = content
        for pat, repl in patterns:
            new_content = re.sub(pat, repl, new_content)
        
        # specific manual fix for audit_core.py line 43 config version which uses os.getenv without default in a way that is safe?
        # os.getenv("EVIDENCE_SCORE_WEIGHTS", "default-v2") is passed to json.dumps as string, which is fine if empty string.
        
        if new_content != content:
            with open(filepath, 'w') as f:
                f.write(new_content)

print("Fixed backend env fallbacks.")
