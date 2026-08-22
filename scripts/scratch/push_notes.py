#!/usr/bin/env python3
import subprocess
import sys

def run(cmd):
    print(f">> Running: {' '.join(cmd)}")
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.stdout:
        print(p.stdout)
    if p.stderr:
        print(p.stderr, file=sys.stderr)
    if p.returncode != 0:
        print(f"FAILED with exit code {p.returncode}", file=sys.stderr)
        sys.exit(p.returncode)
    return p

print("Step 1: Staging files...")
run(["git", "add", "notes/", "docs/", "scripts/capture_screenshots.py", "cli.py", "requirements.txt", "README.md"])

print("Step 2: Checking status...")
run(["git", "status", "--short"])

print("Step 3: Committing...")
run(["git", "commit", "-m", "feat(docs): add interactive notes viewer, screenshot capture tool, and course screenshots"])

print("Step 4: Pushing to learning-resources/l300...")
run(["git", "push", "learning-resources", "l300"])

print("SUCCESS: All changes committed and pushed!")
