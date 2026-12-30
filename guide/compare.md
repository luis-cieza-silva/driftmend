[Guide](README.md)

# Compare the files of a report

A report that comes out every month or every year sometimes changes: a new column moves the others, a name is not the same, or the unit is another one. A script or a formula that worked then fails, or takes other figures without an error.

```
drm compare reports/
drm compare 2023.xlsx 2024.xlsx
```

Give it versions of the same report, as you download them, before cleaning them. It does not compare a file with its clean table.

It puts the files in order, compares each one with the one before, and says which are read in the same way:

```
3 files compared: 2 different forms
  In order of date, each file with the one before.
  The form is where each column is and what it is called.

Files with the same form are together
  Form 1: sales_2022.xlsx and sales_2023.xlsx
  Form 2: sales_2024.xlsx

What changed in sales_2024.xlsx, compared with sales_2023.xlsx

  1.  2 columns are new
      Which           D:E "Central": Units, Amount

  2.  4 columns are in another place
      Which           D:G is now F:I: from "South" to "East"
      Example         D:E was "South", and now it is "Central"
      Why it matters  A script that takes a column by its letter or its place gets other
                      data, without an error.

To read them together
  Form 2 is the newest: adapt the other files to it.
```

- **Changes:** columns that are new, gone, moved or have another name, the unit, the sheets, the type of file, and the row where the header or the data starts.
- **Not changes:** other figures, dates, notes and rows. A table with the last five years, each time others, has the same form.
- **Not compared:** a file that cannot be read appears with the reason. If a sheet has no header, or another table below with its own header, it says so.

Columns are found by their names, with all the lines of the header, and not by their letters. If a name changes, `compare` also looks at the texts of the column:

- **The same column:** "Department" is now "Dept.", and the texts are the same.
- **The same column too:** there is a new title over "Sales", such as "All stores", and no other column has that name. If the title says a unit or a percentage, it is to check.
- **To check:** the name has other words, such as "Dept. of destination", or several new columns have the same texts, or the column has figures, which change every time.
- **Another column:** "Dept. in charge" took its place and has other texts. Then one is gone and the other is new.

It also finds the names that look the same and are not, because a script does not find them: capital letters, a hyphen, "ano" for "año", or a space at the end. It shows what nobody sees: `"Sales" is now "Sales[space]"`.

It says if a wrong encoding damaged the letters of the new file, and what they were: `"JunÃ­n"` may be `"Junín"`. `check` asks for a review if the script uses that column.

It also says if a column keeps its name but has other texts. A name where only the year or the month changes is not a change, but it is said at the end, because a script that looks for the exact name does not find it.

The order comes from the dates in the names or the titles of the files; if one has none, it is the order of the names.

The exit code is 0 if all the files have the same form, 1 if something changed, and 2 if a file could not be compared. Use `--json` to get every column in a program.
