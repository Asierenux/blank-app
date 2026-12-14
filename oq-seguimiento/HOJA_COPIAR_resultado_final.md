# Hoja para copiar: resultado final de la OQ (lo escribe el FP en el Excel)

El FP escribe el resultado y su comentario final **en la misma fila de la OQ, en el Excel**. El flujo lo lleva a todos los pasos de esa OQ en SharePoint.

## 1. Excel OQ_BBDD.xlsm (hoja "OQ"): 2 columnas nuevas AL FINAL
Añádelas a la derecha de la última columna (TALLER_GQA). **No insertes columnas en medio ni cambies las que ya hay.**

| Encabezado (exacto) | Qué se escribe |
|---|---|
| `OQ_RESULTADO_FINAL` | Éxito / Parcial / No éxito / Anulada (mejor como **lista desplegable**: Datos → Validación de datos → Lista) |
| `OQ_CONCLUSION` | Comentario final del FP (texto libre) |

- Se rellena en la fila de la **última versión** de la OQ. Si hay varias versiones con resultado, manda la de versión más alta.
- El resultado se aplica a **todos los pasos** de esa OQ (PLO, OCT1, OCT2…).
- Las OQ con resultado se leen aunque se emitieran hace tiempo, hasta 180 días.

## 2. Script de Excel
Pega el `LeerOQ_xlsm.ts` nuevo en Puente_OQ.xlsx (Automatizar → LeerOQ_xlsm → Editar → borrar todo → pegar → Guardar).

## 3. Lista OQ_Agenda: 2 columnas nuevas
| Nombre | Tipo |
|---|---|
| `RESULTADO_FINAL` | Una línea de texto |
| `CONCLUSION_FP` | Varias líneas de texto (texto sin formato) |

## 4. Flujo "Sincronizar agenda OQ"
**CrearOQ** y **ActualizarOQ** (las dos):

| Campo | Valor (fx) |
|---|---|
| RESULTADO_FINAL | `items('CadaOQ')?['RESULTADO_FINAL']` |
| CONCLUSION_FP | `items('CadaOQ')?['CONCLUSION_FP']` |

**HuellaNueva**: sustituye la expresión entera por esta, que empieza por `'v7|'` y añade los 2 campos:
```
concat('v7|', items('CadaOQ')?['FECHA_PREVISTA'], '|', items('CadaOQ')?['DONDE'], '|', items('CadaOQ')?['MOTIVO'], '|', items('CadaOQ')?['TAREAS_TALLER'], '|', items('CadaOQ')?['TAREAS_FP_DM'], '|', items('CadaOQ')?['REFERENCIA'], '|', items('CadaOQ')?['DURACION'], '|', string(items('CadaOQ')?['ES_ULTIMA_VERSION']), '|', items('CadaOQ')?['TIPO_FECHA'], '|', items('CadaOQ')?['FECHA_TEXTO_ORIGINAL'], '|', items('CadaOQ')?['COCCION'], '|', items('CadaOQ')?['IMPLICADOS'], '|', items('CadaOQ')?['TAREAS_TODAS'], '|', items('CadaOQ')?['RECORRIDO'], '|', items('CadaOQ')?['RESULTADO_FINAL'], '|', items('CadaOQ')?['CONCLUSION_FP'], '|', outputs('TextoAnterior'))
```
Guardar → Probar → Manualmente → Ejecutar.

## 5. Vistas y formatos
- En cada vista: **Editar vista actual** → marca **RESULTADO_FINAL** y **CONCLUSION_FP**.
- Pega de nuevo el formato de tarjetas (`TARJETAS_PEGAR_ESTA.json`) y la cabecera del formulario (`CABECERA_PEGAR_ESTA.json`).

**Resultado:** la tarjeta y la cabecera muestran **"✔ RESULTADO FINAL: ÉXITO"** con la conclusión del FP, en verde (Éxito), ámbar (Parcial), rojo (No éxito) o gris (Anulada).

> Idea para más adelante: una vista **"Pendientes de cierre"** con el filtro *Fecha prevista < Hoy* y *RESULTADO_FINAL está vacío*, para que el FP vea qué OQ le faltan por cerrar.
