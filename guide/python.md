[Guide](README.md)

# Use it in your ETL or in a notebook

You do not need the terminal. Give driftmend your function and the new Excel file. If you want a CSV file, say also where to save it:

```python
import driftmend as drm
import pandas as pd


# 1. Your function: it takes an Excel file and returns a table.
def clean(path):
    df = pd.read_excel(path, sheet_name="Sales")  # opens the sheet "Sales"
    return df[["Product", "Total"]]  # keeps two columns


# 2. drm runs your function and checks the result.
result = drm.run(clean, file="february.xlsx", out="table.csv")

# 3. Use the table only if drm created it.
if result.ok:
    print(result.table)
else:
    print(result)  # what changed and how to fix it
```

- **`result.ok`** says if the table can be trusted.
- **`result.table`** is that table, a DataFrame. If it stopped, there is no table, and using it is an error.
- **`print(result)`** says what changed, in which line of your code, and what to do.
- **`out`** is the path where the table is saved, and you choose it. With only a name, such as `table.csv`, it is saved in the folder from which you run the script. Another folder has to exist: `out="output/table.csv"`. Without `out`, [no CSV file is saved](#save-it-in-another-format).
- **`table.csv`** changes only if the table can be trusted. If not, it still has the last good one.

The first time there is nothing to compare with, so review that table: the next files are compared with it.

## The format that we recommend

**One function that takes the path of the Excel file and returns the table, and does nothing else.** You can call it as you want.

```python
def clean(path):  # 1. takes the path
    df = pd.read_excel(path, sheet_name="Sales")  # 2. reads the file with pandas
    df = df[["Product", "Total"]]  # 3. your changes
    return df  # 4. returns the table
```

driftmend runs the function many times, with copies of the file, to know which columns it uses. That is why:

- **It must not save or send anything,** such as loading a database. Do that later, with `result.table`.
- **The path has to come from outside.** With `pd.read_excel("january.xlsx")` inside, it would always read the same file.
- **The file has to be read inside.** If the function takes a DataFrame that was already read, driftmend cannot see the Excel file.

If you can choose, save it in its own `.py` file and call it `transform`. It is the only format in which driftmend can also [repair the code](run.md#repair-the-script), and it works in the terminal too.

## If your code has another format

| Your code | What to do |
|---|---|
| A function with another name | Nothing. Give it as it is |
| A cell of Colab or Jupyter | Define the function in a cell, and use `drm.run` in another one |
| Lines without a function | Put `def clean(path):` above them, indent them, use `path` in `read_excel` and end with `return df` |
| A function that also loads the database | Divide it in two: one that returns the table and one that loads it |
| A function that takes a DataFrame | Write another one that reads the file and calls it (below) |
| A `.py` file with `transform(path)` | Give its path: `drm.run("transform.py", file=..., out=...)` |
| Code that is not Python, such as R or SQL | It cannot be used with `run`. `drm compare` still says what changed in the Excel files |

For example, with lines without a function:

```python
# Before
df = pd.read_excel("january.xlsx", sheet_name="Sales")
df = df[["Product", "Total"]]


# After
def clean(path):  # the path comes from outside
    df = pd.read_excel(path, sheet_name="Sales")
    df = df[["Product", "Total"]]
    return df  # returns the table
```

And with a function that takes a DataFrame:

```python
def clean(path):
    df = pd.read_excel(path, sheet_name="Sales")  # reads the file here
    return my_function(df)  # and gives the DataFrame to your function
```

## What the function can use from outside

Your imports, your other functions, and plain values, such as `TAX = 1.18` or a list of columns. What cannot be taken, such as a connection to a database or a DataFrame of another cell, gives an error that says its name. Create it inside the function.

## Save it in another format

`out` is only for a CSV file. Without it, driftmend checks the table in the same way and gives it to you in `result.table`. Save it where and how you want:

```python
# 1. Without out, no CSV file is saved.
result = drm.run(clean, file="february.xlsx")

# 2. Use the table only if drm created it.
if result.ok:
    result.table.to_json("february.json")  # or to_excel, to_parquet, to_sql...
else:
    print(result)  # what changed and how to fix it
```

## In an ETL

```python
import sqlite3
import sys

import driftmend as drm
import pandas as pd


# 1. Takes the Excel file and returns the table. It does not load anything.
def clean(path):
    df = pd.read_excel(path, sheet_name="Sales")
    return df[["Product", "Total"]]


# 2. The path of the Excel file comes from the command line.
result = drm.run(clean, file=sys.argv[1])

# 3. If drm did not create the table, the program ends here.
if not result.ok:
    sys.exit(str(result))  # it says why, and ends with an error

# 4. Loads the table that was checked.
with sqlite3.connect("store.db") as database:
    result.table.to_sql("sales", database, if_exists="replace", index=False)
```

If the Excel file changed, the program ends before it loads anything, and the database stays as it was.

## If it stops

- **A column has another name:** it says the line to add, such as `df = df.rename(columns={"Products": "Product"})`. With it, the function reads the new file and also those of before.
- **The new table is right:** review it and use `result = result.accept()`.
- **You want driftmend to repair it:** save the function as `transform` in a `.py` file, and add `fix=True`.

## Options

| Option | What it does |
|---|---|
| `out="table.csv"` | Saves the table as CSV in that path. Without it, use `result.table` |
| `fix=True` | Repairs the script if what changed is clear. Only with a `.py` file |
| `earlier="reports/"` | Takes the files of before of a folder, to compare from the first day |
| `accept_doubts=True` | Gives the table also if it is not sure |
| `state="folder/"` | Where it keeps the files to compare with. Without it, `.driftmend/` next to your code |
| `timeout=300` | The most seconds that the function can take |

- **In Colab, the files of the session are lost when it ends.** Use `state` with a folder of your Google Drive. It was tested in Jupyter, and not in Colab yet.
- **Two functions with the same name in one folder share what is kept.** Give them different names, or use `state`.
