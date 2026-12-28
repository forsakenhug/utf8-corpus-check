"""Read-only UTF-8 preflight for text directories."""
from argparse import ArgumentParser
from pathlib import Path
import json
import os
import sys

DEFAULT_SUFFIXES = {".md", ".txt", ".json", ".jsonl"}

def scan(root, suffixes):
    findings = []
    checked = 0
    def walk_error(exc):
        findings.append({"path": os.path.relpath(exc.filename, root), "error": "unreadable"})
    for parent, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        dirs[:] = sorted(d for d in dirs if d != ".git" and not Path(parent, d).is_junction())
        for name in sorted(files):
            file = Path(parent, name)
            if file.suffix.lower() not in suffixes or file.is_symlink():
                continue
            record = {"path": file.relative_to(root).as_posix()}
            try:
                if not file.is_file():
                    continue
                raw = file.read_bytes()
                checked += 1
                raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                findings.append({**record, "error": "invalid-utf8", "byte_offset": exc.start,
                                 "line": raw.count(b"\n", 0, exc.start) + 1})
            except OSError:
                findings.append({**record, "error": "unreadable"})
    return {"checked": checked, "findings": sorted(findings, key=lambda row: row["path"])}

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--suffix", action="append", help="replace default extensions; repeatable")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error("directory does not exist or is not accessible")
    suffixes = {"." + s.lower().lstrip(".") for s in args.suffix} if args.suffix else DEFAULT_SUFFIXES
    result = scan(args.directory.resolve(), suffixes)
    if args.json:
        print(json.dumps(result, ensure_ascii=True))
    else:
        for row in result["findings"]:
            path = json.dumps(row["path"], ensure_ascii=True)
            if row["error"] == "invalid-utf8":
                print(f'{path}:{row["line"]}: invalid UTF-8 at byte {row["byte_offset"]}')
            else:
                print(f'{path}: unreadable')
        print(f'{result["checked"]} checked; {len(result["findings"])} findings')
    return 2 if any(row["error"] == "unreadable" for row in result["findings"]) else int(bool(result["findings"]))

if __name__ == "__main__":
    sys.exit(main())
