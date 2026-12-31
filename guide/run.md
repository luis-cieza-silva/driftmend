[Guide](README.md)

# Get the table only if it can be trusted

`run` is for a script that nobody watches, such as one in a cron:

```
drm run transform.py 2024.xlsx --out table.csv
```

It does the same as `check`, against the last file that was read well. If all is well, it writes the table. If not, it stops with an error, says why, and leaves `table.csv` as it was. So the next step only happens with a good table:

```
drm run transform.py new.xlsx --out table.csv && python load.py
```

```
table.csv was not updated: the script gives a wrong table with 2024.xlsx
  It still has the data of 2023.xlsx, of 2024-03-05.

What changed from 2023.xlsx to 2024.xlsx
  "Total" moved from B to C, and the script now takes "Store".
  The script would take another column in its place.

Where your code uses it
  transform.py, line 7

What to do now
  To repair the script, add --fix to the command.
  To repair it by hand, correct the script and run it again.

If you think that the new table is right
  1. Open the new table:
      .driftmend/transform.py/pending/table.csv
  2. If it is right, approve it:
      drm accept transform.py
```

- **If it stops, it says how old the table that stayed is:** from which file it was delivered, on which day, and how many times it stopped since then.
- **The first table is the base.** Review it, because the next files are compared with that one.
- **`drm accept transform.py`** delivers the table that was stopped, after you reviewed it. If the table has only the last years, it can stop each time that they move, and you use `accept` again.
- **The script has to go on reading the files of before.** `run` keeps one file of each form with its table, and tests the script with all of them each time. If you correct the script for the new form and it breaks an old one, it stops and says which.
- **`--earlier reports/`** gives it the files of other years at the start. It goes from the newest to the oldest, keeps those that the script reads well and says why it left out the others.
- **It does not review the values**, as `check` does not. If "Lima" is now "LIMA", those rows can be missing without a warning.
- **`--accept-doubts`** delivers the table also if it is not sure. If it is sure that something is wrong, it always stops.
- **`drm history transform.py`** lists the runs, and `drm show transform.py 12` shows what one of them said.

All is kept in `.driftmend/`, next to the script, with copies of the Excel files. It has its own `.gitignore`, so it does not go to Git. Use `--state` to keep it in another folder. In a server, that folder has to stay between runs.

The exit code is 0 if the table was delivered, 1 if it stopped because it would be wrong, and 2 if it is not sure. The table is always CSV.

## Repair the script

```
drm run transform.py 2024.xlsx --out table.csv --fix
```

If all that changed is clear, `--fix` repairs the script and delivers the table. It is clear if there is only one way to repair it: the sheet or a column has another name and it is sure which one it is, or a column is in another place.

A repair adds the new form and keeps the ones of before, so the script still reads the files of other years. It changes only how the script reads the file, and writes the forms in another file next to it:

```python
from transform_forms import read_known

df = read_known(path, sheet_name="Sales")
```

- **Keep both files together.** The script does not need driftmend to use them.
- **It is tested before your script changes.** With a copy, the new file has to be read with the right columns, and the file that is kept of each form has to give the same table as before. If not, your script stays as it was and `run` stops.
- **`drm undo transform.py`** puts back the script of before the last repair. If you edited it after that, it changes nothing and says where the one of before is.
- **It does not guess.** If a column is gone or has another unit, it stops and you decide. If a column may be another one, it asks you.
- **It only repairs scripts that use `pd.read_excel`**, with one sheet and one line of names, and without `usecols`, `index_col`, `names` or `skipfooter`.
- **Review the first table after a repair.** The test does not see everything: it does not review the values, as `check` does not.

If it is not sure that two columns are the same data, `run` stops and asks:

```
Is it the same data?
  "Total" (column B) may now be "Total income" (column B)

What to do now
  If it is the same data, repair the script:
      drm confirm transform.py
  To repair it by hand, correct the script and run it again.
```

**`drm confirm transform.py`** repairs the script with that answer, tests it in the same way and delivers the table. Read the names and the years first: if they are not the same data, the table will be wrong and the test cannot see it. It is another command so that a cron does not confirm what nobody read. If they are not the same, correct the script by hand.
