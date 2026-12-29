# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Until version 1.0, the commands can change.

## [0.1.0] - 2026-12-29

First version on PyPI. It warns and does not repair anything.

- `compare`: says which files of a report changed their form, and what changed.
- `check`: says if a change affects a script that reads the file with pandas, and in which line. It also finds the changes that give a wrong table without an error.
- `run`: delivers the table of a script only if it can be trusted. If not, it stops, keeps the earlier table and says how old it is. With `accept`, `history` and `show`.
- `inspect`: shows what an Excel file contains, and warns about what could lead to wrong data.

It reads `.xlsx` and `.xls` files.
