import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("utf8_corpus_check.py")

class Preflight(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, path, raw):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(raw)
        return file

    def run_cli(self, *flags):
        return subprocess.run([sys.executable, str(CLI), str(self.root), *flags],
                              capture_output=True, text=True)

    def test_reports_all_bad_files_with_offsets(self):
        self.put("docs/a.md", b"---\r\nTitle: caf\xe9\r\n")
        self.put("docs/ref.txt", b"line one\n\xef\n")
        self.put("rows.jsonl", b'{"text":"\xe9"}\n')
        result = self.run_cli("--json")
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(report["checked"], 3)
        self.assertEqual([(x["path"], x["line"], x["byte_offset"]) for x in report["findings"]],
                         [("docs/a.md", 2, 15), ("docs/ref.txt", 2, 9), ("rows.jsonl", 1, 9)])

    def test_preserves_valid_utf8_bom_and_bytes(self):
        raw = b'\xef\xbb\xbf' + "café".encode()
        file = self.put("notes.MD", raw)
        result = self.run_cli("--json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"checked": 1, "findings": []})
        self.assertEqual(file.read_bytes(), raw)

    def test_skips_git_and_unselected_extensions(self):
        self.put(".git/ignore.md", b"\xff")
        self.put("binary.png", b"\xff")
        self.put("note.md", b"ascii")
        self.assertEqual(json.loads(self.run_cli("--json").stdout)["checked"], 1)

    def test_custom_suffix_replaces_defaults(self):
        self.put("notes.md", b"\xff")
        self.put("exports/data.CSV", b"\xff")
        report = json.loads(self.run_cli("--suffix", "csv", "--json").stdout)
        self.assertEqual([x["path"] for x in report["findings"]], ["exports/data.CSV"])

    def test_missing_root_is_usage_error(self):
        result = subprocess.run([sys.executable, str(CLI), str(self.root / "missing")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("directory", result.stderr)

    def test_bom_offset_counts_physical_bytes(self):
        self.put("bad.json", b'\xef\xbb\xbf\xff')
        report = json.loads(self.run_cli("--json").stdout)
        self.assertEqual(report["findings"][0]["byte_offset"], 3)

if __name__ == "__main__":
    unittest.main()
