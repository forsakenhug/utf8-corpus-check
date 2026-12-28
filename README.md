# UTF-8 Corpus Check

Find every non-UTF-8 document in a corpus before a build stops at the first one.
The report names the relative file, line and zero-based byte offset. No text is
printed, uploaded, rewritten or automatically interpreted as another encoding.

```sh
python utf8_corpus_check.py ./provisions
python utf8_corpus_check.py ./provisions --json
python utf8_corpus_check.py ./exports --suffix csv --suffix txt
python -B -m unittest -v
```

Python 3.12+. No dependencies. Checks .md, .txt, .json, and .jsonl recursively
unless extensions are provided. Valid UTF-8 with or without a BOM passes. Exit
codes: 0 clean, 1 invalid text, 2 unreadable path or invalid arguments. Skips
.git, file symlinks and directory links/junctions. Reads one file at a time;
does not check JSON syntax or discover files outside the root. For regllm,
include referenced files under the directory and add any custom extension.
This is a preflight, not a patch to regllm.
