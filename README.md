# driftmend

[Español](https://github.com/luis-cieza-silva/driftmend/blob/main/README.es.md)

**Your Python script makes a table from an Excel file that is updated from time to time. One day the file comes with a change, and the script fails or makes a wrong table without a warning.**

![In January the column is called Product and the script makes the table. In February it is called Products and the script fails.](assets/problem.en.svg)

**driftmend (`drm`) finds the change and tells you how to fix your script:**

![drm compares the new Excel file with the last one and runs your script. If it runs well, the table is created. If a change affects it, it tells you what changed and how to fix it.](assets/how-it-works.en.svg)

## Try it

```
pip install driftmend pandas
```

Copy this code to a file `quickstart.py` and run it. You do not need any Excel file: the code creates two examples.

```python
import driftmend as drm
import pandas as pd

# 1. Two example files. In February, "Product" is now called "Products".
products = ["Coffee", "Bread", "Milk", "Cheese", "Rice", "Sugar", "Pasta", "Oil"]
january = pd.DataFrame({"Product": products, "Total": range(100, 108)})
february = pd.DataFrame({"Products": products, "Total": range(200, 208)})
january.to_excel("january.xlsx", index=False)  # saves the January file
february.to_excel("february.xlsx", index=False)  # and the February one


# 2. Your code: it takes an Excel file and returns a table.
def clean(path):
    df = pd.read_excel(path)  # opens the Excel file
    return df[["Product", "Total"]]  # keeps two columns


# 3. drm runs it with each Excel file and checks the result.
# January: creates the table.
print(drm.run(clean, file="january.xlsx", out="january_table.csv"))
# February: finds the change and tells you.
print(drm.run(clean, file="february.xlsx", out="february_table.csv"))
```

With January, `january_table.csv` is created. With February, drm tells you what changed, where, and how to fix it:

![The message of drm: the column Product is now called Products, your code uses it in line 15, and the line that fixes it.](assets/message.en.svg)

## Fix it

Add the line that drm gave you and run the file again:

```python
def clean(path):
    df = pd.read_excel(path)
    df = df.rename(columns={"Products": "Product"})  # new: gives it the old name
    return df[["Product", "Total"]]
```

Now `february_table.csv` is created too:

| Product | Total |
|---|---|
| Coffee | 200 |
| Bread | 201 |
| … | … |

## Use it with your script

Copy this template and change what the comments say:

```python
import driftmend as drm
import pandas as pd


# 1. Your function: it takes an Excel file and returns a table.
def prepare(path):
    df = pd.read_excel(path)  # opens your Excel file
    # Put your transformations here.
    return df  # the final table


# 2. drm runs your function and checks the result.
result = drm.run(
    prepare,
    file="january.xlsx",  # your Excel file
    out="january_table.csv",  # where to save the table
)

# 3. Use the table only if drm created it.
if result.ok:
    df = result.table  # your table, for an analysis, a chart or a database
else:
    print(result)  # what changed and how to fix it
```

You choose where the table is saved: `out` is its path. With only the name, it is saved in the folder from which you run the script. To use another one, which has to exist, write for example `out="output/january_table.csv"`. If you do not need a CSV file, leave out `out` and use `result.table`.

The first time, use an Excel file with which your script already makes a correct table, and review it: drm compares the next files with it. After that, run it again with each new Excel file. If the file always has the same name, you do not have to change anything.

## Before you use it

- **drm checks the structure of the Excel file, and not its values.** If "Lima" becomes "LIMA", it does not warn you.
- **Your function runs several times.** Do not save or send anything inside it: do that later, with `result.table`.
- **Everything happens on your computer, without AI.** drm keeps copies of the Excel files in the folder `.driftmend`, to be able to compare.

It needs Python 3.12 or newer. The project is in early development and can change.

## What else it can do

- [Use it in an ETL, or if your code has another format](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/python.md)
- [Repair the script automatically](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/run.md#repair-the-script)
- [Use it from the terminal](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/run.md)
- [Use it with an AI agent](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/ai-agents.md)
- [Compare or inspect Excel files, and all the commands](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/README.md)

[Changelog](https://github.com/luis-cieza-silva/driftmend/blob/main/CHANGELOG.md) · [License: MIT](https://github.com/luis-cieza-silva/driftmend/blob/main/LICENSE)
