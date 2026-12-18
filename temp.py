import re

with open('frontend/src/App.jsx', encoding='utf-8') as f:
    lines = f.readlines()

stack = []
for i, line in enumerate(lines):
    for m in re.finditer(r'[{}]', line):
        char = m.group()
        if char == '{':
            stack.append(i + 1)
        elif char == '}':
            if stack:
                stack.pop()
            else:
                print(f"Unmatched }} at line {i + 1}")

print(f"Unmatched {{ remaining: {stack}")
