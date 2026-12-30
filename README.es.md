# driftmend

[English](https://github.com/luis-cieza-silva/driftmend/blob/main/README.md)

**Tu script lee un reporte en Excel que sale una y otra vez. Un día el reporte cambia, y el script falla o da una tabla equivocada sin ningún error. driftmend encuentra qué cambió, detiene la tabla equivocada y puede reparar el script.**

## Cómo funciona

Ya tienes un script de Python que convierte un Excel en una tabla. En lugar de ejecutarlo directamente, lo ejecutas con `drm run`. Antes de darte la tabla, driftmend compara el Excel nuevo con el último que tu script leyó bien:

- **Si tu script lo sigue leyendo bien,** te da la tabla.
- **Si algo cambió y la tabla saldría mal, o no está seguro,** se detiene, te dice qué cambió y conserva tu última tabla buena.
- **Si el cambio es claro,** puede reparar tu script cuando se lo pides.

## Ejemplo: las ventas de una tienda

Cada mes la tienda recibe un Excel con sus ventas. Este script toma las columnas `Producto` y `Total`:

```python
# transformar.py
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Ventas")
    return df[["Producto", "Total"]]
```

### Enero: la primera tabla

Este es `enero.xlsx`:

| Producto | Total |
|---|---|
| Café | 120 |
| Pan | 150 |
| … | … |

```
drm run transformar.py enero.xlsx --out tabla.csv
```

driftmend ejecuta el script, guarda el resultado en `tabla.csv` y recuerda cómo es este Excel.

### Febrero: el Excel cambió

Alguien le cambió el nombre a una columna. Era **Producto**, y en `febrero.xlsx` es **Productos**:

| **Productos** | Total |
|---|---|
| Café | 135 |
| Pan | 165 |
| … | … |

El script busca `Producto`, que ya no existe. Usas el mismo comando con el archivo nuevo:

```
drm run transformar.py febrero.xlsx --out tabla.csv
```

driftmend se detiene, y `tabla.csv` sigue teniendo las ventas de enero. Entre otras cosas, dice:

```
1.  "Producto" is now "Productos" (8 of 8 texts are the same)
    Where           line 7 of transformar.py
    Why it matters  The script looks for the name of before.
```

Es decir: la línea 7 de tu script usa `Producto`, y esa columna ahora se llama `Productos`. Lo sabe porque los nombres son casi iguales y los ocho productos son los mismos.

### La reparación

Agrega `--fix` al mismo comando:

```
drm run transformar.py febrero.xlsx --out tabla.csv --fix
```

Ahora tu script entiende los dos nombres, y `tabla.csv` tiene las ventas de febrero:

| Producto | Total |
|---|---|
| Café | 135 |
| Pan | 165 |
| … | … |

## Qué saber antes de usarlo

Funciona en la terminal y desde Python, en tu computadora. No usa IA ni envía nada a ningún lugar. Nunca modifica tus Excel, y solo cambia tu script si se lo pides. Sus mensajes están en inglés.

**Estado:** desarrollo inicial. Los comandos todavía pueden cambiar.

## Instalar

```
pip install driftmend
```

Necesita Python 3.12 o más reciente. Instálalo en el mismo entorno que tu script, con pandas y lo demás que use. El comando es `drm`, y `driftmend` hace lo mismo.

Para ver qué versión tienes, usa `drm --version`. Para actualizarlo, usa lo mismo con lo que lo instalaste:

| Lo instalaste con | Para actualizarlo |
|---|---|
| `pip install driftmend` | `pip install --upgrade driftmend` |
| `uv add driftmend`, en un proyecto | `uv sync --upgrade-package driftmend` |
| `uv tool install driftmend` | `uv tool upgrade driftmend` |

## Úsalo con tu script, en la terminal

1. **Pon tu código en una función `transform(path)`, en un archivo `.py`**, como en el ejemplo. Lee un Excel con pandas, devuelve la tabla (un DataFrame) y no hace nada más.
2. **Haz la primera tabla con un archivo que tu script lea bien, y revísala.** Los siguientes archivos se comparan con ese.
3. **Usa el mismo comando con cada archivo nuevo.**

Si se detiene, mira qué dice:

| Qué dice | Qué hacer |
|---|---|
| Que uses `--fix` («To repair the script: use the same command with --fix») | Hazlo: el cambio es claro, y driftmend repara el script |
| ¿Es el mismo dato? («Is it the same data?») | Lee los nombres. Si lo es, `drm confirm transformar.py` repara el script |
| La tabla está bien, después de que la revisaste | `drm accept transformar.py` la entrega |
| Cualquier otra cosa | Corrige el script a mano y usa `run` otra vez |

`drm undo transformar.py` vuelve al script anterior a una reparación.

## Úsalo en tu ETL o en un notebook

Sin la terminal, y con una función que se llame como quieras:

```python
import driftmend
import pandas as pd


def limpiar(archivo):
    df = pd.read_excel(archivo, sheet_name="Ventas")
    return df[["Producto", "Total"]]


resultado = driftmend.run(limpiar, file="febrero.xlsx", out="tabla.csv")

if resultado.ok:
    print(resultado.table)  # un DataFrame, listo para cargar en tu base
else:
    print(resultado)  # qué cambió, en qué línea y qué hacer
```

Funciona igual en un programa y en Jupyter.

**Te recomendamos este formato:** una función que recibe la ruta del Excel, lo lee con pandas, devuelve la tabla y no hace nada más. Cargar la tabla en una base va después, con `resultado.table`. Si además la guardas en su propio archivo `.py` y la llamas `transform`, driftmend también puede repararla.

**Si tu código es distinto,** casi siempre basta un cambio pequeño:

| Tu código | Qué hacer |
|---|---|
| Una función con otro nombre | Nada: úsala como está |
| Una celda de Colab o Jupyter | Define la función en una celda y usa `driftmend.run` en otra |
| Líneas sueltas, sin función | Pon `def limpiar(archivo):` arriba, agrega sangría, usa `archivo` en `read_excel` y termina con `return df` |
| Una función que también carga la base | Divídela en dos: una devuelve la tabla y otra la carga |
| Código que no es Python, como R o SQL | No funciona con `run`. `drm compare` sí te dice qué cambió en los Excel |

La [guía](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/python.md), en inglés, tiene un ETL completo y las demás opciones.

## Solo mirar los archivos

Sin cambiar ni guardar nada:

```
drm check transformar.py --before enero.xlsx --after febrero.xlsx
drm compare reportes/
drm inspect febrero.xlsx
```

`check` dice si un cambio afecta a tu script, `compare` dice qué archivos cambiaron de forma e `inspect` muestra qué contiene un Excel. La [guía](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/README.md), en inglés, tiene el detalle de cada comando.

## Para agentes de código

Agrega `--ai` para obtener texto simple con valores exactos, o `--json` para programas. El código de salida de `run` es 0 si entregó la tabla, 1 si estaría equivocada y 2 si no es seguro; [aquí](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/README.md#exit-codes) están los demás. Puedes pegar esto en tu `AGENTS.md` o `CLAUDE.md`:

```markdown
## Reportes en Excel
- Obtén las tablas con `drm run <script> <archivo> --out <tabla>.csv --ai`, no ejecutando el script solo.
- Si se detiene, dile al usuario qué cambió. La tabla no se actualizó.
- Si dice que el cambio es claro, puedes usar `--fix`. Después muéstrale al usuario qué cambió en el script.
- Si pregunta «Is it the same data?», pregúntale al usuario. Nunca uses `drm confirm`, `drm accept` ni `--accept-doubts` por tu cuenta.
- Para ver un Excel, usa `drm inspect <archivo> --ai`.
```

## Límites

- **Revisa la forma del archivo y no sus valores.** Si «Lima» ahora es «LIMA», esas filas pueden faltar sin aviso.
- **Ejecuta tu script muchas veces,** con tus permisos. Por eso `transform` no debe guardar ni enviar nada.
- **Si confirmas dos columnas que no son el mismo dato, la tabla sale mal,** y ninguna prueba puede notarlo.
- **Solo repara scripts que usan `pd.read_excel`,** con una hoja y una línea de nombres. [Más sobre las reparaciones](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/run.md#repair-the-script).
- **Lee archivos `.xlsx` y `.xls`,** y la tabla siempre es CSV.

[Cambios](https://github.com/luis-cieza-silva/driftmend/blob/main/CHANGELOG.md) · [Licencia: MIT](https://github.com/luis-cieza-silva/driftmend/blob/main/LICENSE)
