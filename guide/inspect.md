[Guide](README.md)

# Inspect a file

```
drm inspect report.xlsx
```

It reads an `.xlsx` or `.xls` file and shows three things:

1. **What to review**, first what can give wrong data. It says what happens, with an example of the file, where it is, why it matters and what to do.
2. **The sheets**, with those that have the same layout together.
3. **An example of the data:** the titles and first rows of one sheet, placed as in Excel.

## What it can find

They are fixed rules, and not an AI. If a file has a problem that is not here, `inspect` does not see it, and "Nothing to review" does not mean that the values are right.

| What it finds | Example |
|---|---|
| Numbers that Excel shows divided | Excel shows 149,277.5 and the file has 149,277,471.5 |
| Hidden rows, columns or sheets | Rows 9 to 52 are hidden, with older years |
| A code for missing data | -999999.999 repeats |
| Totals that add that code | -9999999.99 |
| Columns outside of what Excel prints | The newest years are not in the print area |
| Formulas without a saved result | A program wrote the file, and nobody opened it in Excel |
| Formulas with an old result | The file asks Excel to calculate again |
| Cells with an empty text | A formula that was never calculated |
| Sheets with macros, which are not read | |
| Zeros that look like empty cells | |
| Dates that are not possible | |
| Content under merged cells | |
| Cells that look empty because of their format | |
| Rows too short to be seen | |
| Text with the color of its background | White on white |
| A wrong extension | The name says `.xls` and the content is `.xlsx` |

## Other things to see

If a sheet has a print area, `inspect` takes those rows from its columns and says how much content is outside: auxiliary calculations, notes, or data, such as newer years, if nobody updated the area. If there is content right next to it, `inspect` says in which columns the table may continue. Use `--range` to see them, because only the first cells of each row are shown. The area is only a hint, because nobody may have updated it.

To see only how many sheets it has, all the cells of a sheet, or some of them:

```
drm inspect report.xlsx --list-sheets
drm inspect report.xlsx --sheet "Table 1"
drm inspect report.xlsx --sheet "Table 1" --range A1:F40
```

`--sheet` takes a name or a position, counting hidden sheets: `1` or `sheet1` is the first, and `-1` or `sheet-1` is the last. If a sheet has a name such as `2005`, the name wins.

It shows up to 1,000 cells, or fewer if they are long, and says how to see the rest; use `--limit` to change it. If the file cannot be read, the exit code is not zero.

Reports often repeat a table in many sheets, such as one for each year. `inspect` says which sheets have the same layout, and this shows only what changes between them:

```
drm inspect report.xlsx --differences
drm inspect report.xlsx --differences --sheet "Table 2"
```

It shows the titles, units, labels, periods, formats and hidden or merged cells that are not the same. Of the figures, it only says in which ranges they change. What it does not mention is the same in both sheets, and if something does not fit, it says it and how to see it. Two sheets have the same layout if up to about a quarter of the content changes, without counting the figures, and each cell is compared with the one in the same place: if a sheet has one more row in the middle, everything below counts as a change.

Both commands read `.xlsx` and `.xls` files. If a file is an `.xlsm`, `.xlsb` or `.ods`, or has a password, the error says so and how to get a copy that it can read. It looks at the content, so a wrong extension does not matter.

## Output for AI agents

With `--ai`, `inspect` prints exact values with the format of each cell. If a row has many numbers together, it shows only the first and the last one and says how many there are. Add `--all-numbers` to see them all. The summary has a size limit, so it fits in the context of the agent, and shows only what changes in the sheets with the same layout as another one.
