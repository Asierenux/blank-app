# Hoja para copiar — "Todo lo implicado en la OQ"

Con esto, cada tarjeta y el formulario muestran **todos los talleres y zonas implicados** en la OQ: OCT1, OCT2/EXT, OCT3/FMU, PLO/FLUX, OVE, GQA, FP/DM, Preparación, Confección, Terminación y **Cocción**. El formulario muestra también el **recorrido completo** (todos los pasos con su fecha) y **las tareas de todos los talleres**.

Orden recomendado: 1 → 2 → 3 → 4 → 5 → 6.

---

## 1. Lista OQ_Agenda: 4 columnas nuevas

**+ Agregar columna** para cada una. Créalas **primero con el nombre en mayúsculas**, que es el nombre interno que usa el flujo. Cuando estén creadas, cámbiales el nombre visible si quieres.

| Crear con nombre | Tipo | Nombre visible (opcional, después) |
|---|---|---|
| `COCCION` | Una línea de texto | Cocción |
| `IMPLICADOS` | Una línea de texto | Implicados |
| `TAREAS_TODAS` | Varias líneas de texto (texto sin formato) | Todas las tareas |
| `RECORRIDO` | Varias líneas de texto (texto sin formato) | Recorrido de la OQ |

> En las columnas de varias líneas, abre **Más opciones** y deja *Usar texto enriquecido* en **No**.

## 2. Script de Excel (LeerOQ_xlsm)

En Excel Online: **Automatizar → LeerOQ_xlsm → Editar**. Borra todo el contenido y pega el nuevo `officescript/LeerOQ_xlsm.ts`. Después **Guardar script**.

Ahora el script devuelve además `COCCION`, `IMPLICADOS`, `TAREAS_TODAS` y `RECORRIDO`. Está probado con el Excel real: 569 filas, sin errores.

## 3. Flujo "Sincronizar agenda OQ"

### 3a. CrearOQ y ActualizarOQ: mapear los 4 campos
Si no ves los campos nuevos, en *List Name* elige otra lista, vuelve a OQ_Agenda y revisa que los demás campos siguen rellenos.

| Campo | Valor (fx) |
|---|---|
| COCCION | `items('CadaOQ')?['COCCION']` |
| IMPLICADOS | `items('CadaOQ')?['IMPLICADOS']` |
| TAREAS_TODAS | `items('CadaOQ')?['TAREAS_TODAS']` |
| RECORRIDO | `items('CadaOQ')?['RECORRIDO']` |

Haz lo mismo en **las dos** acciones: CrearOQ y ActualizarOQ.

### 3b. HuellaNueva: sustituir la expresión
Así se reescriben todas las OQ una vez y, a partir de entonces, se detecta cualquier cambio en estos campos. Abre **HuellaNueva → Inputs**, borra la expresión y pega esta:
```
concat('v4|', items('CadaOQ')?['FECHA_PREVISTA'], '|', items('CadaOQ')?['DONDE'], '|', items('CadaOQ')?['MOTIVO'], '|', items('CadaOQ')?['TAREAS_TALLER'], '|', items('CadaOQ')?['TAREAS_FP_DM'], '|', items('CadaOQ')?['REFERENCIA'], '|', items('CadaOQ')?['DURACION'], '|', string(items('CadaOQ')?['ES_ULTIMA_VERSION']), '|', items('CadaOQ')?['TIPO_FECHA'], '|', items('CadaOQ')?['FECHA_TEXTO_ORIGINAL'], '|', items('CadaOQ')?['COCCION'], '|', items('CadaOQ')?['IMPLICADOS'], '|', items('CadaOQ')?['TAREAS_TODAS'], '|', items('CadaOQ')?['RECORRIDO'], '|', outputs('TextoAnterior'))
```

### 3c. (Opcional, una sola vez) rellenar también las OQ antiguas
En **LeerOQ → diasAtras** pon `330`, ejecuta el flujo una vez y vuelve a dejarlo en `30`.

### 3d. Guardar y probar
**Guardar → Probar → Manualmente**. La primera ejecución actualiza todas las OQ, porque la huella ahora empieza por `v4|`. La segunda ya no debería actualizar casi ninguna.

## 4. Vistas: añadir las columnas

El formato de tarjeta solo puede leer las columnas que están **en la vista**. En **Agenda semanal** y en **Pendientes** (y en cualquier otra vista con tarjetas): **Editar vista actual** → marca **COCCION** e **IMPLICADOS** → Aceptar.

## 5. Formato de las tarjetas

Abre la vista → **Formato de la vista actual → Opciones avanzadas**. Pega el JSON que tengas aplicado ahora, ya actualizado:
- `sharepoint/formato_estilo_app.json`, o
- `sharepoint/formato_estilo_app_ancho.json`.

Añade a cada tarjeta:
- un chip morado **COCCIÓN** junto a Preparación, Confección y Terminación;
- una línea **IMPLICADOS**, por ejemplo: `OCT1 · OCT2 · PLO/FLUX · Preparación · Confección · Terminación · Cocción`.

## 6. Formulario (cabecera)

Abre un elemento → **Editar formulario → Configurar diseño → Encabezado**. Pega `sharepoint/formulario_cabecera.json` (o `formulario_cabecera_ficha.json` si usas esa).

La cabecera muestra ahora, en **una sola línea compacta** al pie:
- el chip de **Cocción** junto a los demás pasos;
- **IMPLICADOS**: OCT1 · OCT2 · PLO/FLUX · …;
- **RECORRIDO**: `1 · OCT1 · 09/12/2026 ▸ 2 · OCT2 · 14/12/2026`;

---

## 7. Cuerpo del formulario: todas las tareas, con letra normal

Las tareas de todos los talleres no van en la cabecera, porque ocupan demasiado. Van en el cuerpo, en la sección **2 · Qué hay que hacer**.

Abre un elemento → **Editar formulario → Configurar diseño → Cuerpo** → pega `sharepoint/formulario_cuerpo.json` → Guardar.

Cambios respecto al cuerpo anterior:
- **2 · Qué hay que hacer**: empieza por **Todas las tareas**. "Tareas del taller" y "Tareas FP / DM" pasan al final.
- **3 · Puesta en fabricación**: se añade **Cocción**.
- **4 · Datos de origen**: se añaden **Implicados** y **Recorrido de la OQ**.

> Los nombres del JSON son los **nombres visibles** de las columnas: *Todas las tareas*, *Cocción*, *Implicados* y *Recorrido de la OQ* (paso 1). Si no les cambiaste el nombre, sustitúyelos por `TAREAS_TODAS`, `COCCION`, `IMPLICADOS` y `RECORRIDO`.

## 8. Paso propio para PLO/FLUX (incluido en el mismo script)

Si una OQ tiene tareas para PLO/FLUX en el Excel, el script crea un **paso 0 de PLO/FLUX** con su propia tarjeta y su propio seguimiento.
- **Fecha:** la de la primera ejecución. PLO prepara o bloquea el material antes del paso 1.
- **Tareas del taller:** el texto de PLO/FLUX.
- **Recorrido:** empieza por `0 · PLO/FLUX · 09/12/2026 (antes del paso 1)`.
- **Paso anterior del paso 1:** muestra el estado de PLO, por ejemplo "PLO/FLUX · Éxito · comentarios".
- **Color:** las tarjetas y la cabecera de PLO salen en **rosa oscuro**.
- **Cuándo no se crea:** si la OQ no tiene tareas para PLO, o si PLO ya figura como taller de ejecución.

**En el flujo no hay que cambiar nada:** el paso de PLO lleva la clave `OQxxxxx-v#0` y entra por CrearOQ como las demás. Con tu Excel salen 295 pasos de PLO (con `diasAtras` = 400) y ninguna clave repetida.

Para aplicarlo: pega el script nuevo (paso 2), y vuelve a pegar las tarjetas y la cabecera (pasos 5 y 6), que ahora incluyen el color de PLO.

> Si queréis que PLO vea solo sus OQ: crea una vista copiando "Agenda semanal" y añade el filtro **Taller contiene PLO**.

### Notas
- Para el script, "implicado" significa que el taller tiene tareas en el Excel, distintas de vacío, "-", "RAS" o "N/A", o que es uno de los talleres donde se ejecuta un paso.
- Si en el Excel la OQ tiene "OCT2/EXT" pero ya aparece OCT2 como taller de ejecución, no se repite.
- Las OQ que no se actualicen (anteriores a `diasAtras`) muestran estas zonas vacías. Ese caso no da error: simplemente no se ven.
