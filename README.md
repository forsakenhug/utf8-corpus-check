# UTF-8 Corpus Check

Find every non-UTF-8 document in a corpus before a build stops at the first one.
The report names the relative file, line and zero-based byte offset. No text is
printed, uploaded or rewritten. The default check does not interpret files as another encoding.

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

## Diagnose UTF-8 versus Windows CP932

In a directory of rhythm-game charts or other mixed-encoding text files:

```sh
python utf8_corpus_check.py ./Songs --suffix tja --suffix def --compare-cp932 --json
```

This optional comparison uses Python's strict UTF-8 and Windows CP932 codecs.
It distinguishes `utf8-bom`, `invalid-utf8-bom`, `utf8-only`, `cp932-only`,
`ambiguous` (both decode but produce different text), `same-text`, and
`neither`. A UTF-8 BOM is treated as an explicit marker. A result of
`ambiguous` is not evidence for which encoding the author intended.
The exit code still reflects the original UTF-8 check, not the comparison.
No file changes or chart contents are produced. CP932 is a specific Windows
variant of Shift-JIS; this comparison does not emulate a game's detector
or verify that a file will render correctly in the game.
