# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Until version 1.0, the commands can change.

## [0.1.0] - not published yet

First version on PyPI. The command is `drm`, and also `driftmend`.

- `compare`: says which files of a report changed their form, and what changed.
- `check`: says if a change affects a script that reads the file with pandas, and in which line. It also finds the changes that give a wrong table without an error.
- `run`: delivers the table of a script only if it can be trusted. If not, it stops, keeps the earlier table and says how old it is. With `accept`, `history` and `show`.
- `run --fix`: repairs the script if what changed is clear, and tests the repair before it changes the script. The script still reads the files of before.
- `confirm`: repairs it when it is not sure that two columns are the same data, after a person says so.
- `undo`: puts back the script of before a repair.
- `inspect`: shows what an Excel file contains, and warns about what could lead to wrong data.

It reads `.xlsx` and `.xls` files.
