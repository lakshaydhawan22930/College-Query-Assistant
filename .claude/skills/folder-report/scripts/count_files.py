"""Count files in a folder and print a JSON summary.

Usage: python count_files.py <folder>
"""
import json
import os
import sys

SKIP_DIRS = {".git", ".claude", "node_modules", "__pycache__", ".venv", "venv", "dist"}


def scan(folder):
    by_extension = {}
    files = []

    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = os.path.join(root, name)
            ext = os.path.splitext(name)[1].lower() or "(no extension)"
            size = os.path.getsize(path)
            by_extension[ext] = by_extension.get(ext, 0) + 1
            files.append((os.path.relpath(path, folder), size))

    files.sort(key=lambda f: f[1], reverse=True)
    return {
        "folder": os.path.abspath(folder),
        "total_files": len(files),
        "total_size_kb": round(sum(s for _, s in files) / 1024, 1),
        "by_extension": dict(sorted(by_extension.items(), key=lambda e: -e[1])),
        "largest_files": [
            {"path": p, "size_kb": round(s / 1024, 1)} for p, s in files[:5]
        ],
    }


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    print(json.dumps(scan(target), indent=2))
