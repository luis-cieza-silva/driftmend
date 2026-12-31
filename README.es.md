# driftmend

[English](https://github.com/luis-cieza-silva/driftmend/blob/main/README.md)

**Tu script de Python genera una tabla a partir de un Excel que se actualiza cada cierto tiempo. Un día el Excel llega con un cambio, y el script falla o genera una tabla equivocada sin avisar.**

![En enero la columna se llama Producto y el script genera la tabla. En febrero se llama Productos y el script falla.](https://raw.githubusercontent.com/luis-cieza-silva/driftmend/main/assets/problem.es.svg)

**driftmend (`drm`) detecta el cambio y te dice cómo corregir tu script:**

![drm compara el Excel nuevo con el anterior y ejecuta tu script. Si se ejecuta bien, se genera la tabla. Si un cambio lo afecta, te dice qué cambió y cómo corregirlo.](https://raw.githubusercontent.com/luis-cieza-silva/driftmend/main/assets/how-it-works.es.svg)

## Pruébalo

```
pip install driftmend pandas
```

Copia este código en un archivo `quickstart.py` y ejecútalo. No necesitas ningún Excel: el código crea dos de ejemplo.

```python
import driftmend
import pandas as pd

# 1. Dos Excel de ejemplo. En febrero, "Producto" pasó a llamarse "Productos".
productos = ["Café", "Pan", "Leche", "Queso", "Arroz", "Azúcar", "Fideos", "Aceite"]
enero = pd.DataFrame({"Producto": productos, "Total": range(100, 108)})
febrero = pd.DataFrame({"Productos": productos, "Total": range(200, 208)})
enero.to_excel("enero.xlsx", index=False)
febrero.to_excel("febrero.xlsx", index=False)


# 2. Tu código: recibe un Excel y devuelve una tabla.
def limpiar(archivo):
    df = pd.read_excel(archivo)
    return df[["Producto", "Total"]]


# 3. drm lo ejecuta con cada Excel y revisa el resultado.
print(driftmend.run(limpiar, file="enero.xlsx", out="enero_tabla.csv"))
print(driftmend.run(limpiar, file="febrero.xlsx", out="febrero_tabla.csv"))
```

Con enero se crea `enero_tabla.csv`. Con febrero, drm te dice qué cambió, dónde y cómo corregirlo:

![El mensaje de drm: la columna Producto ahora se llama Productos, tu código la usa en la línea 15, y la línea que la corrige.](https://raw.githubusercontent.com/luis-cieza-silva/driftmend/main/assets/message.es.svg)

## Corrígelo

Agrega la línea que te dio drm y ejecuta el archivo otra vez:

```python
def limpiar(archivo):
    df = pd.read_excel(archivo)
    df = df.rename(columns={"Productos": "Producto"})  # línea nueva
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
import driftmend
import pandas as pd


def limpiar(archivo):
    df = pd.read_excel(archivo)
    # Pon aquí tus transformaciones.
    return df


resultado = driftmend.run(
    limpiar,
    file="enero.xlsx",  # tu Excel
    out="enero_tabla.csv",  # la tabla que quieres generar
)

if resultado.ok:
    df = resultado.table  # tu tabla, para un análisis, un gráfico o una base de datos
else:
    print(resultado)  # qué cambió y cómo corregirlo
```

La primera vez, usa un Excel con el que tu script ya genera una tabla correcta, y revísala: drm comparará con él los siguientes. Después, cambia `file` y `out` con cada Excel nuevo.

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
