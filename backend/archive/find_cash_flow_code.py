with open('backend/app/api/routers/drill_down.py', 'r') as f:
    lines = f.readlines()

print("File total lines:", len(lines))
for i, line in enumerate(lines):
    if 'cash' in line.lower() or 'flow' in line.lower() or 'def ' in line:
        print(f"Line {i+1}: {line.strip()}")
