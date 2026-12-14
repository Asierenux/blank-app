# Hoja para copiar: "Paso anterior" abre la ficha de ese paso

Al pulsar el cuadro **PASO ANTERIOR ↗ abrir** de una tarjeta, se abre directamente la ficha del paso anterior. Para eso, el flujo guarda el número (ID) del elemento anterior en una columna nueva.

## 1. Lista OQ_Agenda: columna nueva
**+ Agregar columna → Número** → nombre `PASO_ANTERIOR_ID` → 0 decimales → Guardar.

## 2. Flujo "Sincronizar agenda OQ"
En **CrearOQ** y en **ActualizarOQ**, campo **PASO_ANTERIOR_ID** → fx → pega:
```
if(equals(length(outputs('BuscarAnterior')?['body/value']), 0), null, first(outputs('BuscarAnterior')?['body/value'])?['ID'])
```
Si no ves el campo, en *List Name* elige otra lista y vuelve a OQ_Agenda.

En **HuellaNueva**, cambia solo el principio `'v4|'` por `'v5|'`. Así se rellenan todas las OQ en la siguiente ejecución.

**Guardar → Probar → Manualmente → Ejecutar**.

## 3. Vistas
En cada vista con tarjetas: ⌄ → **Editar vista actual** → marca **PASO_ANTERIOR_ID** → Aceptar.
Después: ⌄ → **Dar formato a la vista actual** → **Opciones avanzadas** → pega `sharepoint/formato_estilo_app.json` → Guardar.

Mientras una OQ aún no tenga PASO_ANTERIOR_ID, el enlace abre la lista con todos sus pasos, igual que ahora.
