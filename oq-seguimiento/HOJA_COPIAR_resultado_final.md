# Hoja para copiar: resultado final y conclusión del FP

El FP escribe el resultado y su conclusión final **en la fila de la OQ, en el Excel**. El flujo los lleva a **todos los pasos** de esa OQ (PLO, OCT1, OCT2…) en SharePoint, y se ven en la tarjeta y en la cabecera de la ficha.

Hazlo en este orden (unos 15 minutos).

## 1. Lista OQ_Agenda: 2 columnas nuevas
Configuración de la lista → Crear columna:

| Nombre (exacto) | Tipo |
|---|---|
| `RESULTADO_FINAL` | Una línea de texto |
| `CONCLUSION_FP` | Varias líneas de texto (texto sin formato) |

## 2. Excel OQ_BBDD.xlsm (hoja "OQ"): 2 columnas nuevas AL FINAL
Añádelas a la derecha de la última columna (TALLER_GQA). **No insertes columnas en medio ni cambies las que ya hay.**

| Encabezado (exacto) | Qué se escribe |
|---|---|
| `OQ_RESULTADO_FINAL` | Éxito / Parcial / No éxito / Anulada |
| `OQ_CONCLUSION` | Comentario final del FP (texto libre) |

Lista desplegable para OQ_RESULTADO_FINAL: selecciona la columna → **Datos → Validación de datos → Permitir: Lista** → Origen: `Éxito;Parcial;No éxito;Anulada`. Escríbelo con las tildes exactas: la tarjeta colorea según ese texto.

- Se rellena en la fila de la **última versión** de la OQ. Si varias versiones tienen resultado, manda la de versión más alta.
- Las OQ con resultado se leen aunque se emitieran hace tiempo, hasta 180 días.

## 3. Script de Excel
Puente_OQ.xlsx → Automatizar → LeerOQ_xlsm → Editar → borrar todo → pegar `LeerOQ_xlsm.ts` → Guardar.
(Este script ya trae también los implicados en orden de proceso: PLO → OCT1 → OCT2/EXT → OCT3 → OVE → GQA → FP.)

## 4. Flujo "Sincronizar agenda OQ"
En **CrearOQ** y en **ActualizarOQ** (en las dos), rellena los 2 campos nuevos con fx:

| Campo | Valor (fx) |
|---|---|
| RESULTADO_FINAL | `items('CadaOQ')?['RESULTADO_FINAL']` |
| CONCLUSION_FP | `items('CadaOQ')?['CONCLUSION_FP']` |

**HuellaNueva**: sustituye la expresión entera por esta (empieza por `'v7|'`, así se reescriben todas las OQ una vez):
```
concat('v7|', items('CadaOQ')?['FECHA_PREVISTA'], '|', items('CadaOQ')?['DONDE'], '|', items('CadaOQ')?['MOTIVO'], '|', items('CadaOQ')?['TAREAS_TALLER'], '|', items('CadaOQ')?['TAREAS_FP_DM'], '|', items('CadaOQ')?['REFERENCIA'], '|', items('CadaOQ')?['DURACION'], '|', string(items('CadaOQ')?['ES_ULTIMA_VERSION']), '|', items('CadaOQ')?['TIPO_FECHA'], '|', items('CadaOQ')?['FECHA_TEXTO_ORIGINAL'], '|', items('CadaOQ')?['COCCION'], '|', items('CadaOQ')?['IMPLICADOS'], '|', items('CadaOQ')?['TAREAS_TODAS'], '|', items('CadaOQ')?['RECORRIDO'], '|', items('CadaOQ')?['RESULTADO_FINAL'], '|', items('CadaOQ')?['CONCLUSION_FP'], '|', outputs('TextoAnterior'))
```
Guardar → Probar → Manualmente → Ejecutar.

## 5. Vistas y formatos
1. En cada vista (Agenda semanal, Calendario, Pendientes…): **Editar vista actual** → marca **RESULTADO_FINAL** y **CONCLUSION_FP** → Aceptar. Si no están en la vista, la tarjeta no los ve.
2. Formato de vista → Opciones avanzadas → pega `TARJETAS_PEGAR_ESTA.json` → Guardar.
3. Abre una OQ → Editar formulario → Configurar diseño:
   - **Encabezado** → pega `CABECERA_PEGAR_ESTA.json`
   - **Cuerpo** → pega `CUERPO_PEGAR_ESTA.json` (añade los 2 campos en la sección 4)

## 6. Vista "Pendientes de cierre" (para el FP)
Crear vista → Lista → nombre **Pendientes de cierre**:
- Filtro: **Fecha prevista** es menor que `[Hoy]` **Y** **RESULTADO_FINAL** es igual a *(vacío)* **Y** **¿Seguido?** es igual a **Sí**
- Ordenar por Fecha prevista, ascendente. Agrupar por OQ.
- Columnas: OQ, Taller, Resultado, Comentarios, Seguido por, RESULTADO_FINAL.

Así el FP ve las OQ ya seguidas en taller a las que les falta su conclusión.

## Cómo probarlo
Escribe en el Excel, en una OQ reciente: `OQ_RESULTADO_FINAL = Éxito` y `OQ_CONCLUSION = Prueba de cierre`. Ejecuta el flujo. En todas las tarjetas de esa OQ debe salir la caja verde **"✔ RESULTADO FINAL: ÉXITO"** con "Prueba de cierre" debajo. Después bórralo del Excel y vuelve a ejecutar el flujo.

**Colores:** verde = Éxito, ámbar = Parcial, rojo = No éxito, gris = Anulada.
