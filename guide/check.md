[Guide](README.md)

# Check if a change affects your script

```
drm check transform.py --before 2023.xlsx --after 2024.xlsx
```

`--before` is a file that the script reads well, and `--after` is the new one. The script needs a function `transform(path)` that reads one Excel file with pandas and returns a DataFrame:

```python
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Sales")
    df = df[["Department", "Amount"]]
    return df.groupby("Department", as_index=False).sum()
```

```
The new file affects your script: it stops.
  Line 6: KeyError: ['Department'] not in index

What affects it
  Lines 6 and 7: "Department" is now "Dept." (20 of 20 texts are the same).
    Clear: there is one way to repair it.

It changed, and does not affect it
  "Amount" moved from C to D: the script looks for it by its name.
```

It also finds the change that gives a wrong table without an error, such as a script that takes the third column when the third one is now another. To know it, `check` runs the script many times with one column changed in memory, and sees if the table changes. So:

- **`transform` has to do nothing else.** If it also saves in a database, that happens too. It runs in this computer with your permissions, without your environment variables.
- **pandas and what the script needs have to be installed** in the same Python as driftmend.
- **It never says that all is well if it could not check it**, for example if the script reads the file without pandas.
- **Figures that are saved as text:** if the new file has some and the script leaves them out or reads them badly, it says in which cells they are. If the script reads them well, it says nothing.
- **The decimal mark of those figures:** `1.234,56` and `1,234.56` are the same figure. All the column says which one it has. If all are as `1.234`, it can be 1234 or 1.234, so it asks for a review. Figures that Excel keeps as numbers do not have this problem.
- **It does not review the values.** If "Lima" is now "LIMA" and the script looks for "Lima", it may not see it.

The exit code is 0 if the change does not affect the script, 1 if it does, and 2 if it is not sure and somebody has to look.
