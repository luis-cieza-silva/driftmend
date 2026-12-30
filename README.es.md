# driftmend

[English](https://github.com/luis-cieza-silva/driftmend/blob/main/README.md)

**Tu script lee un reporte en Excel que sale una y otra vez. Un día el reporte cambia, y el script falla o da una tabla equivocada sin ningún error. driftmend encuentra qué cambió, detiene la tabla equivocada y puede reparar el script.**

## Un ejemplo

Una tienda recibe cada mes un reporte de ventas, y este script toma dos de sus columnas:

```python
# transformar.py
import pandas as pd


def transform(path):
    df = pd.read_excel(path, sheet_name="Ventas")
    return df[["Producto", "Total"]]
```

En enero funciona. En febrero alguien escribe **Productos** en lugar de **Producto** y agrega una columna:

`enero.xlsx`

| Producto | Total |
|---|---|
| Café | 120 |
| Pan | 150 |

`febrero.xlsx`

| Productos | Categoría | Total |
|---|---|---|
| Café | Bebidas | 135 |
| Pan | Panadería | 165 |

Con febrero el script falla. driftmend dice por qué y no toca la tabla de enero:

```
$ drm run transformar.py febrero.xlsx --out tabla.csv

Stopped with febrero.xlsx: the script does not read well the new file.
  tabla.csv is as it was before.

What affects it
  Line 7: "Producto" is now "Productos" (8 of 8 texts are the same).
    Clear: there is one way to repair it.
```

Con `--fix`, repara el script y entrega la tabla de febrero. El script sigue leyendo el archivo de enero:

```
$ drm run transformar.py febrero.xlsx --out tabla.csv --fix

Repaired and delivered: 8 rows of febrero.xlsx in tabla.csv.
```

Los dos bloques están abreviados, y los archivos tienen ocho productos.

Funciona en la terminal, en tu computadora. No usa IA ni envía nada a ningún lugar. Nunca modifica tus Excel, y solo cambia tu script si se lo pides. Sus mensajes están en inglés.

**Estado:** desarrollo inicial. Los comandos todavía pueden cambiar.

## Instalar

```
pip install driftmend
```

Necesita Python 3.12 o más reciente. Instálalo en el mismo entorno que tu script, con pandas y lo demás que use. El comando es `drm`, y `driftmend` hace lo mismo.

## Inicio rápido

**1. Tu script necesita una función `transform(path)`** que lea un Excel con pandas, devuelva un DataFrame y no haga nada más, como en el ejemplo.

**2. Haz la primera tabla** con un archivo que el script lea bien, y revísala. Los siguientes archivos se comparan con ese:

```
drm run transformar.py enero.xlsx --out tabla.csv
```

**3. Usa el mismo comando con cada archivo nuevo.** Si el script lo sigue leyendo bien, obtienes la tabla. Si no, se detiene, dice por qué y `tabla.csv` queda como estaba:

```
drm run transformar.py febrero.xlsx --out tabla.csv
```

**4. Si se detuvo, elige qué hacer:**

| Qué dice | Qué hacer |
|---|---|
| El cambio es claro («What changed is clear») | Agrega `--fix` al mismo comando: repara el script |
| ¿Es el mismo dato? («Is it the same data?») | Lee los nombres. Si lo es, `drm confirm transformar.py` repara el script |
| La tabla está bien, después de que la revisaste | `drm accept transformar.py` la entrega |
| Cualquier otra cosa | Corrige el script a mano y usa `run` otra vez |

`drm undo transformar.py` vuelve al script anterior a una reparación.

**Para solo mirar,** sin cambiar ni guardar nada:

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
