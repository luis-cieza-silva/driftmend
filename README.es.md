# driftmend

[English](https://github.com/luis-cieza-silva/driftmend/blob/main/README.md)

**Tu script de Python genera una tabla a partir de un Excel que se actualiza cada cierto tiempo. Un día el Excel llega con un cambio, y el script falla o genera una tabla equivocada sin avisar.**

![En enero la columna se llama Producto y el script genera la tabla. En febrero se llama Productos y el script falla.](assets/problem.es.svg)

**driftmend (`drm`) detecta el cambio y te dice cómo corregir tu script:**

![drm compara el Excel nuevo con el anterior y ejecuta tu script. Si se ejecuta bien, se genera la tabla. Si un cambio lo afecta, te dice qué cambió y cómo corregirlo.](assets/how-it-works.es.svg)

## Pruébalo

```
pip install driftmend pandas
```

Copia este código en un archivo `quickstart.py` y ejecútalo. No necesitas ningún Excel: el código crea dos de ejemplo.

```python
import driftmend as drm
import pandas as pd

# 1. Dos Excel de ejemplo. En febrero, "Producto" pasó a llamarse "Productos".
productos = ["Café", "Pan", "Leche", "Queso", "Arroz", "Azúcar", "Fideos", "Aceite"]
enero = pd.DataFrame({"Producto": productos, "Total": range(100, 108)})
febrero = pd.DataFrame({"Productos": productos, "Total": range(200, 208)})
enero.to_excel("enero.xlsx", index=False)  # guarda el Excel de enero
febrero.to_excel("febrero.xlsx", index=False)  # y el de febrero


# 2. Tu código: recibe un Excel y devuelve una tabla.
def limpiar(archivo):
    df = pd.read_excel(archivo)  # abre el Excel
    return df[["Producto", "Total"]]  # se queda con dos columnas


# 3. drm lo ejecuta con cada Excel y revisa el resultado.
# Enero: genera la tabla.
print(drm.run(limpiar, file="enero.xlsx", out="enero_tabla.csv"))
# Febrero: encuentra el cambio y te avisa.
print(drm.run(limpiar, file="febrero.xlsx", out="febrero_tabla.csv"))
```

Con enero se crea `enero_tabla.csv`. Con febrero, drm te dice qué cambió, dónde y cómo corregirlo:

![El mensaje de drm: la columna Producto ahora se llama Productos, tu código la usa en la línea 15, y la línea que la corrige.](assets/message.es.svg)

## Corrígelo

Agrega la línea que te dio drm y ejecuta el archivo otra vez:

```python
def limpiar(archivo):
    df = pd.read_excel(archivo)
    df = df.rename(columns={"Productos": "Producto"})  # nueva: pone el nombre de antes
    return df[["Producto", "Total"]]
```

Ahora también se crea `febrero_tabla.csv`:

| Producto | Total |
|---|---|
| Café | 200 |
| Pan | 201 |
| … | … |

## Úsalo con tu script

Copia esta plantilla y cambia lo que dicen los comentarios:

```python
import driftmend as drm
import pandas as pd


# 1. Tu función: recibe un Excel y devuelve una tabla.
def preparar(archivo):
    df = pd.read_excel(archivo)  # abre tu Excel
    # Pon aquí tus transformaciones.
    return df  # la tabla final


# 2. drm ejecuta tu función y revisa el resultado.
resultado = drm.run(
    preparar,
    file="enero.xlsx",  # tu Excel
    out="enero_tabla.csv",  # dónde guardar la tabla
)

# 3. Usa la tabla solo si drm la generó.
if resultado.ok:
    df = resultado.table  # tu tabla, para un análisis, un gráfico o una base de datos
else:
    print(resultado)  # qué cambió y cómo corregirlo
```

Tú eliges dónde se guarda la tabla: `out` es su ruta. Con solo el nombre, se guarda en la carpeta desde donde ejecutas el script. Para usar otra, que ya debe existir, escribe por ejemplo `out="salidas/enero_tabla.csv"`. Si no necesitas un CSV, quita `out` y usa `resultado.table`.

La primera vez, usa un Excel con el que tu script ya genera una tabla correcta, y revísala: drm comparará con él los siguientes. Después, ejecútalo otra vez con cada Excel nuevo. Si el archivo siempre tiene el mismo nombre, no tienes que cambiar nada.

## Antes de usarlo

- **drm revisa la estructura del Excel, no sus valores.** Si «Lima» pasa a ser «LIMA», no te avisa.
- **Tu función se ejecuta varias veces.** No guardes ni envíes nada dentro de ella: hazlo después, con `resultado.table`.
- **Todo ocurre en tu computadora, sin IA.** drm guarda copias de los Excel en la carpeta `.driftmend`, para poder comparar.

Necesita Python 3.12 o más reciente. El proyecto está en desarrollo inicial y puede cambiar.

## Qué más puede hacer

Las guías están en inglés:

- [Usarlo en un ETL, o si tu código tiene otro formato](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/python.md)
- [Reparar el script automáticamente](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/run.md#repair-the-script)
- [Usarlo desde la terminal](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/run.md)
- [Usarlo con un agente de IA](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/ai-agents.md)
- [Comparar o revisar archivos de Excel, y todos los comandos](https://github.com/luis-cieza-silva/driftmend/blob/main/guide/README.md)

[Cambios](https://github.com/luis-cieza-silva/driftmend/blob/main/CHANGELOG.md) · [Licencia: MIT](https://github.com/luis-cieza-silva/driftmend/blob/main/LICENSE)
