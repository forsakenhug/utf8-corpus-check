"""Read-only UTF-8 preflight for text directories."""
from argparse import ArgumentParser
from pathlib import Path
import json
import os
import sys

DEFAULT_SUFFIXES = {".md", ".txt", ".json", ".jsonl"}

def compare_cp932(raw):
    """Classify compatible decodings without guessing the intended text."""
    if raw.startswith(b"\xef\xbb\xbf"):
        try:
            raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            return "invalid-utf8-bom"
        return "utf8-bom"
    candidates = {}
    for encoding in ("utf-8", "cp932"):
        try:
            candidates[encoding] = raw.decode(encoding, errors="strict")
        except UnicodeDecodeError:
            pass
    if len(candidates) == 2:
        return "same-text" if candidates["utf-8"] == candidates["cp932"] else "ambiguous"
    if candidates:
        return "utf8-only" if "utf-8" in candidates else "cp932-only"
    return "neither"


def scan(root, suffixes, compare_legacy=False):
    findings = []
    checked = 0
    comparisons = []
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
                if compare_legacy:
                    comparisons.append({**record, "classification": compare_cp932(raw)})
                raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                findings.append({**record, "error": "invalid-utf8", "byte_offset": exc.start,
                                 "line": raw.count(b"\n", 0, exc.start) + 1})
            except OSError:
                findings.append({**record, "error": "unreadable"})
    result = {"checked": checked, "findings": sorted(findings, key=lambda row: row["path"])}
    if compare_legacy:
        result["cp932_comparison"] = sorted(comparisons, key=lambda row: row["path"])
    return result

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--suffix", action="append", help="replace default extensions; repeatable")
    parser.add_argument("--compare-cp932", action="store_true", help="classify strict UTF-8 and Windows CP932 compatibility")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error("directory does not exist or is not accessible")
    suffixes = {"." + s.lower().lstrip(".") for s in args.suffix} if args.suffix else DEFAULT_SUFFIXES
    result = scan(args.directory.resolve(), suffixes, args.compare_cp932)
    if args.json:
        print(json.dumps(result, ensure_ascii=True))
    else:
        for row in result["findings"]:
            path = json.dumps(row["path"], ensure_ascii=True)
            if row["error"] == "invalid-utf8":
                print(f'{path}:{row["line"]}: invalid UTF-8 at byte {row["byte_offset"]}')
            else:
                print(f'{path}: unreadable')
        for row in result.get("cp932_comparison", []):
            print(f'{json.dumps(row["path"], ensure_ascii=True)}: {row["classification"]}')
        print(f'{result["checked"]} checked; {len(result["findings"])} findings')
    return 2 if any(row["error"] == "unreadable" for row in result["findings"]) else int(bool(result["findings"]))

if __name__ == "__main__":
    sys.exit(main())
