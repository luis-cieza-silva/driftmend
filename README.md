# driftmend

**Your script reads an Excel report that comes out again and again. One day the report changes, and the script fails, or gives a wrong table without an error. driftmend finds what changed, stops the wrong table, and can repair the script.**

[Español](#español) · [For coding agents](#for-coding-agents) · [Changelog](https://github.com/luis-cieza-silva/driftmend/blob/main/CHANGELOG.md)

It works in the terminal, on your computer. It uses no AI and sends nothing anywhere. It never changes your Excel files, and it changes your script only if you ask for it, with `--fix` or `confirm`.

**Status:** early development. The commands can still change.

## Install

It needs Python 3.12 or newer.

```
pip install driftmend
```

The command is `drm`. `driftmend` does the same, if another program already uses that name.

`check` and `run` execute your script, so install driftmend in the same Python environment as your script, with pandas and everything else that it uses. `compare` and `inspect` work without pandas.

## Quick start

**1. Your script needs a function `transform(path)`** that reads one Excel file with pandas, returns a DataFrame and does nothing else:

```python
# transform.py
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Sales")
    return df[["Department", "Amount"]]
```

**2. Make the first table** with a file that the script reads well, and review it. The next files are compared with this one:

```
drm run transform.py 2023.xlsx --out table.csv
```

**3. Use the same command with each new file.** If the script still reads it well, you get the table. If not, `run` stops, says why, and `table.csv` stays as it was:

```
drm run transform.py 2024.xlsx --out table.csv
```

**4. If it stopped, choose what to do:**

| What it says | What to do |
|---|---|
| What changed is clear | `drm run transform.py 2024.xlsx --out table.csv --fix` repairs the script |
| "Is it the same data?" | Read the names. If it is, `drm confirm transform.py` repairs the script |
| The table is right, after you reviewed it | `drm accept transform.py` delivers it |
| Anything else | Correct the script by hand, and use `run` again |

`drm undo transform.py` goes back to the script of before a repair.

To only look, without changing or saving anything:

| Command | What it says |
|---|---|
| `drm check transform.py --before 2023.xlsx --after 2024.xlsx` | If what changed affects your script, and in which line |
| `drm compare reports/` | Which files of a report changed their form, and what changed |
| `drm inspect report.xlsx` | What an Excel file contains, and what could lead to wrong data |

## For coding agents

Add `--ai` to any of these commands: `inspect`, `compare`, `check`, `run`, `accept`, `confirm` and `undo`. It prints plain text with exact values, without colors or shortened texts. For programs, use `--json`.

No command waits for an answer while it runs. The exit code says what happened:

| Command | 0 | 1 | 2 |
|---|---|---|---|
| `compare` | the same form | something changed | a file could not be compared |
| `check` | the script is not affected | it is affected | it is not sure, or the command is wrong |
| `run` | the table was delivered | it stopped: the table would be wrong | it stopped: it is not sure, or the command is wrong |

You can paste this in the `AGENTS.md` or `CLAUDE.md` of your project:

```markdown
## Excel reports
- Get the tables with `drm run <script> <file> --out <table>.csv --ai`, not by running the script alone.
- If it stops, tell the user what changed. The table was not updated.
- If it says that the change is clear, you can use `--fix`. Then show the user what changed in the script.
- If it asks "Is it the same data?", ask the user. Never use `drm confirm`, `drm accept` or `--accept-doubts` on your own.
- To see an Excel file, use `drm inspect <file> --ai`.
```

Asking the user matters: if two columns are not the same data, the table is wrong and no test can see it.

## Compare the files of a report

A report that comes out every month or every year sometimes changes: a new column moves the others, a name is not the same, or the unit is another one. A script or a formula that worked then fails, or takes other figures without an error.

```
drm compare reports/
drm compare 2023.xlsx 2024.xlsx
```

Give it versions of the same report, as you download them, before cleaning them. It does not compare a file with its clean table.

It puts the files in order, compares each one with the one before, and says which are read in the same way:

```
3 files compared: 2 different forms
In the order of their dates, each one with the file before.

  Form 1: sales_2022.xlsx, sales_2023.xlsx
  Form 2: sales_2024.xlsx

What changed in sales_2024.xlsx (before: sales_2023.xlsx)
  Sheet "Sales"
    New: 2 columns
      D:E  "Central": Units, Amount
    Moved: 4 columns
      D:G is now F:I, 2 columns to the right: from "South › Units" to "East › Amount"
    Careful if you read by letter: 4 letters now have other data
      D:E was "South", and now it is "Central"
      F:G was "East", and now it is "South"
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

## Check if a change affects your script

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

## Get the table only if it can be trusted

`run` is for a script that nobody watches, such as one in a cron:

```
drm run transform.py 2024.xlsx --out table.csv
```

It does the same as `check`, against the last file that was read well. If all is well, it writes the table. If not, it stops with an error, says why, and leaves `table.csv` as it was. So the next step only happens with a good table:

```
drm run transform.py new.xlsx --out table.csv && python load.py
```

```
Stopped with 2024.xlsx: the script does not read well the new file.
  table.csv is as it was before.
  Last delivered there: 2023.xlsx, on 2024-03-05.
  Compared with 2023.xlsx.

What affects it
  Line 6: "Amount" moved from C to D, and the script now takes "Region".
    Clear: there is one way to repair it.

What to do
  What changed is clear. To repair the script, use --fix.
  If the warning is right, correct the script and use run again.
  If the table is right, use accept. The table is in:
    .driftmend/transform.py/pending/table.csv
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

### Repair the script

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
  "Sales" (column B)
    seems to be now "Total income" (column B)
  If it is, use: drm confirm transform.py
```

**`drm confirm transform.py`** repairs the script with that answer, tests it in the same way and delivers the table. Read the names and the years first: if they are not the same data, the table will be wrong and the test cannot see it. It is another command so that a cron does not confirm what nobody read. If they are not the same, correct the script by hand.

## Inspect a file

```
drm inspect report.xlsx
```

Shows the sheets of an `.xlsx` or `.xls` file, the first and last rows of one of them placed as in Excel, and warnings about anything that could lead to wrong data, such as hidden rows, text with the color of its background, or numbers that Excel shows divided by 1,000.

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

## Output of inspect for AI agents

With `--ai`, `inspect` prints exact values with the format of each cell. If a row has many numbers together, it shows only the first and the last one and says how many there are. Add `--all-numbers` to see them all. The summary has a size limit, so it fits in the context of the agent, and shows only what changes in the sheets with the same layout as another one.

## Earlier versions

driftmend used to turn an Excel file into tables with a recipe, using the command `convert` and another `check`. They are not part of it any more. The last version with them is in the tag [`recipes-final`](https://github.com/luis-cieza-silva/driftmend/tree/recipes-final).

## License

[MIT](https://github.com/luis-cieza-silva/driftmend/blob/main/LICENSE).

## Español

**Tu script lee un reporte en Excel que sale una y otra vez. Un día el reporte cambia, y el script falla o da una tabla equivocada sin ningún error. driftmend encuentra qué cambió, detiene la tabla equivocada y puede reparar el script.**

Funciona en la terminal, en tu computadora. No usa IA ni envía nada a ningún lugar. Nunca modifica tus Excel, y solo cambia tu script si se lo pides, con `--fix` o `confirm`. Sus mensajes están en inglés.

**Estado:** desarrollo inicial. Los comandos todavía pueden cambiar.

### Instalar

Necesita Python 3.12 o más reciente.

```
pip install driftmend
```

El comando es `drm`. `driftmend` hace lo mismo, por si otro programa ya usa ese nombre.

`check` y `run` ejecutan tu script, así que instala driftmend en el mismo entorno de Python que tu script, con pandas y lo demás que use. `compare` e `inspect` funcionan sin pandas.

### Inicio rápido

**1. Tu script necesita una función `transform(path)`** que lea un Excel con pandas, devuelva un DataFrame y no haga nada más:

```python
# transformar.py
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Ventas")
    return df[["Departamento", "Monto"]]
```

**2. Haz la primera tabla** con un archivo que el script lea bien, y revísala. Los siguientes archivos se comparan con ese:

```
drm run transformar.py 2023.xlsx --out tabla.csv
```

**3. Usa el mismo comando con cada archivo nuevo.** Si el script lo sigue leyendo bien, obtienes la tabla. Si no, `run` se detiene, dice por qué y `tabla.csv` queda como estaba:

```
drm run transformar.py 2024.xlsx --out tabla.csv
```

**4. Si se detuvo, elige qué hacer:**

| Qué dice | Qué hacer |
|---|---|
| El cambio es claro («What changed is clear») | `drm run transformar.py 2024.xlsx --out tabla.csv --fix` repara el script |
| ¿Es el mismo dato? («Is it the same data?») | Lee los nombres. Si lo es, `drm confirm transformar.py` repara el script |
| La tabla está bien, después de que la revisaste | `drm accept transformar.py` la entrega |
| Cualquier otra cosa | Corrige el script a mano y usa `run` otra vez |

`drm undo transformar.py` vuelve al script anterior a una reparación.

Para solo mirar, sin cambiar ni guardar nada:

| Comando | Qué dice |
|---|---|
| `drm check transformar.py --before 2023.xlsx --after 2024.xlsx` | Si lo que cambió afecta a tu script y en qué línea |
| `drm compare reportes/` | Qué archivos de un reporte cambiaron de forma y qué cambió |
| `drm inspect reporte.xlsx` | Qué contiene un Excel y qué podría llevar a datos incorrectos |

**Si usas un agente de código,** agrega `--ai` a los comandos y pega en su `AGENTS.md` o `CLAUDE.md` las reglas de [For coding agents](#for-coding-agents). La más importante: el agente nunca debe usar `confirm` ni `accept` por su cuenta, porque si dos columnas no son el mismo dato, la tabla sale mal y ninguna prueba puede notarlo.

### Comparar los archivos de un reporte

```
drm compare reportes/
drm compare 2023.xlsx 2024.xlsx
```

Dale versiones del mismo reporte, tal como las descargas, antes de limpiarlas. No compara un archivo con su tabla limpia.

Un reporte que sale cada mes o cada año a veces cambia: una columna nueva mueve a las demás, un nombre ya no es el mismo o la unidad es otra. `compare` ordena los archivos, compara cada uno con el anterior y dice cuáles se leen de la misma manera, cuáles no y qué cambió, con la letra de cada columna antes y ahora. También avisa qué letras tienen ahora otro dato, porque quien lee por letra tomaría otras cifras sin ver ningún error.

- **Son cambios:** columnas nuevas, quitadas, movidas o con otro nombre, la unidad, las hojas, el tipo de archivo y la fila donde empiezan el encabezado o los datos.
- **No son cambios:** otras cifras, fechas, notas y filas.
- **Cuando cambia un nombre,** también mira los textos de la columna. Si «Departamento» pasa a «Dpto.» y los textos coinciden, es la misma. Si el nombre trae otras palabras, como «Dpto. de destino», o la columna es de cifras, pide revisarla. Si otra columna con otros textos ocupó su lugar, dice que una se quitó y la otra es nueva.
- **También avisa** si una columna conserva su nombre pero tiene otros textos, y si en un nombre solo cambió el año o el mes.
- **Sin comparar:** un archivo que no se puede leer aparece con el motivo. Si una hoja no tiene encabezado, o tiene otra tabla debajo con su propio encabezado, lo dice.

El código de salida es 0 si todos tienen la misma forma, 1 si algo cambió y 2 si algún archivo no se pudo comparar. Con `--json`, un programa recibe el detalle de cada columna.

### Revisar si un cambio afecta a tu script

```
drm check transformar.py --before 2023.xlsx --after 2024.xlsx
```

`--before` es un archivo que el script lee bien y `--after` es el nuevo. El script necesita una función `transform(path)` que lea un Excel con pandas y devuelva un DataFrame. `check` dice si el cambio lo afecta, en qué línea y si el arreglo es claro. También encuentra el cambio que da una tabla equivocada sin ningún error, como cuando el script toma la tercera columna y ahora la tercera es otra.

Para saberlo, ejecuta el script muchas veces con una columna cambiada en memoria y mira si la tabla cambia. Por eso:

- **`transform` no debe hacer nada más.** Si también guarda en una base de datos, eso ocurre. Se ejecuta en tu computadora con tus permisos, sin tus variables de entorno.
- **pandas y lo que necesite el script deben estar instalados** en el mismo Python que driftmend.
- **Nunca dice que todo está bien si no lo pudo revisar**, por ejemplo si el script lee el archivo sin pandas.
- **Cifras guardadas como texto:** si el archivo nuevo tiene algunas y el script las pierde o las lee mal, dice en qué celdas están. Si las lee bien, no avisa.
- **No revisa los valores.** Si «Lima» ahora es «LIMA» y el script busca «Lima», puede no verlo.

El código de salida es 0 si el cambio no afecta al script, 1 si lo afecta y 2 si no es seguro y alguien debe mirarlo.

### Obtener la tabla solo si es confiable

`run` es para un script que nadie vigila, como uno en un cron:

```
drm run transformar.py 2024.xlsx --out tabla.csv && python cargar.py
```

Hace lo mismo que `check`, contra el último archivo que se leyó bien. Si todo está bien, escribe la tabla. Si no, se detiene con un error, dice por qué y deja `tabla.csv` como estaba, así que la carga no ocurre.

- **Si se detiene, dice qué tan antigua es la tabla que quedó:** de qué archivo salió, qué día se entregó y cuántas veces se detuvo desde entonces.
- **La primera tabla es la base.** Revísala, porque los siguientes archivos se comparan con ese.
- **`drm accept transformar.py`** entrega la tabla detenida, después de que la revises. Si la tabla solo trae los últimos años, puede detenerse cada vez que estos se mueven, y usas `accept` otra vez.
- **El script debe seguir leyendo los archivos anteriores.** `run` guarda un archivo de cada formato con su tabla y prueba el script con todos cada vez. Si lo corriges para el formato nuevo y se daña uno anterior, se detiene y dice cuál.
- **`--earlier reportes/`** le da los archivos de otros años al inicio. Va del más nuevo al más antiguo, guarda los que el script lee bien y dice por qué dejó fuera a los demás.
- **No revisa los valores**, igual que `check`. Si «Lima» ahora es «LIMA», esas filas pueden faltar sin aviso.
- **`--accept-doubts`** entrega la tabla aunque no esté seguro. Si está seguro de que algo está mal, siempre se detiene.
- **`drm history transformar.py`** lista las ejecuciones y `drm show transformar.py 12` muestra qué dijo una.

Todo se guarda en `.driftmend/`, junto al script, con copias de los Excel. Tiene su propio `.gitignore`, así que no se sube a Git. Con `--state` se guarda en otra carpeta. En un servidor, esa carpeta debe conservarse entre ejecuciones.

El código de salida es 0 si entregó la tabla, 1 si se detuvo porque estaría equivocada y 2 si no es seguro. La tabla siempre es CSV.

#### Reparar el script

```
drm run transformar.py 2024.xlsx --out tabla.csv --fix
```

Si todo lo que cambió es claro, `--fix` repara el script y entrega la tabla. Es claro si hay una sola forma de repararlo: la hoja o una columna tiene otro nombre y es seguro cuál es, o una columna está en otro lugar.

Una reparación agrega la forma nueva y conserva las anteriores, así que el script sigue leyendo los archivos de otros años. Solo cambia cómo el script lee el archivo, y guarda las formas en otro archivo junto a él, como `transformar_forms.py`.

- **Los dos archivos deben ir juntos.** El script no necesita driftmend para usarlos.
- **Se prueba antes de cambiar tu script.** Con una copia, el archivo nuevo debe leerse con las columnas correctas, y el archivo guardado de cada forma debe dar la misma tabla que antes. Si no, tu script queda como estaba y `run` se detiene.
- **`drm undo transformar.py`** recupera el script anterior a la última reparación. Si lo editaste después, no cambia nada y dice dónde está el anterior.
- **No adivina.** Si una columna ya no está o tiene otra unidad, se detiene y tú decides. Si podría ser otra, te pregunta.
- **Solo repara scripts que usan `pd.read_excel`**, con una hoja y una línea de nombres, y sin `usecols`, `index_col`, `names` ni `skipfooter`.
- **Revisa la primera tabla después de una reparación.** La prueba no lo ve todo: no revisa los valores, igual que `check`.

Si no es seguro que dos columnas sean el mismo dato, `run` se detiene y pregunta, por ejemplo, si "Ventas" es ahora "Ingresos totales". **`drm confirm transformar.py`** repara el script con esa respuesta, lo prueba de la misma forma y entrega la tabla. Antes lee bien los nombres y los años: si no son el mismo dato, la tabla saldrá mal y la prueba no puede notarlo. Es otro comando para que un cron no confirme lo que nadie leyó. Si no son el mismo dato, corrige el script a mano.

### Inspeccionar un archivo

```
drm inspect reporte.xlsx
drm inspect reporte.xlsx --sheet "Cuadro 1" --range A1:F40
```

El primer comando resume un `.xlsx` o `.xls`: las hojas, las primeras y últimas filas de una de ellas y avisos sobre lo que podría llevar a datos incorrectos, como filas ocultas, texto del color de su fondo o cifras que Excel muestra divididas entre mil. El segundo muestra las celdas de una hoja o un rango. La hoja se elige por nombre o por posición: `1` o `sheet1` es la primera y `-1` o `sheet-1`, la última. Con `--list-sheets` solo se ve cuántas hojas hay y cuáles son.

Los reportes suelen repetir una tabla en muchas hojas, como una por año. `inspect` dice qué hojas tienen la misma estructura, y con `--differences` muestra solo lo que cambia entre ellas: títulos, unidades, etiquetas, periodos, formatos y celdas ocultas o combinadas. De las cifras, solo dice en qué rangos cambian. Lo que no menciona es igual en las dos hojas.

Los dos comandos leen archivos `.xlsx` y `.xls`. Si el archivo es `.xlsm`, `.xlsb` u `.ods`, o tiene contraseña, el error lo dice y explica cómo obtener una copia que sí pueda leer. Mira el contenido, así que no importa si la extensión está mal.

Los dos comandos muestran por defecto una vista para personas, que acorta textos y redondea números largos. Un agente de IA debe agregar `--ai`, que muestra los valores exactos en texto simple, con el formato de cada celda. Si una fila tiene muchos números seguidos, `inspect` muestra solo el primero y el último y dice cuántos hay. Con `--all-numbers` se ven todos. Los dos también tienen `--json`, para programas.

Si una hoja tiene un área de impresión, `inspect` toma esas filas de sus columnas y dice cuánto contenido queda fuera: cálculos auxiliares, notas o datos, como los años más recientes, si nadie actualizó el área. Si hay contenido justo al lado, `inspect` avisa en qué columnas puede continuar la tabla. Para verlas usa `--range`, porque solo se muestran las primeras celdas de cada fila. El área es solo una pista, porque puede que nadie la haya actualizado.

### Versiones anteriores

Antes, driftmend convertía un Excel en tablas con una receta, con el comando `convert` y otro `check`. Ya no son parte del programa. La última versión que los tiene está en la etiqueta [`recipes-final`](https://github.com/luis-cieza-silva/driftmend/tree/recipes-final).
