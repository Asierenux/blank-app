# Hoja para copiar: ver TODOS los pasos anteriores en la tarjeta

Ahora "Paso anterior" muestra solo el paso inmediatamente anterior. Con este cambio muestra **todos**, del más reciente al más antiguo:

```
OCT1 · Pendiente
PLO/FLUX · Éxito · paletas bloqueadas
```

## 1. Flujo "Sincronizar agenda OQ" → acción **TextoAnterior**
Inputs → borra la expresión → fx → pega:
```
if(equals(length(outputs('BuscarAnterior')?['body/value']), 0), '', concat(concat(first(outputs('BuscarAnterior')?['body/value'])?['field_10'], ' · ', if(and(equals(coalesce(first(outputs('BuscarAnterior')?['body/value'])?['field_26']?['Value'], 'Pendiente'), 'Pendiente'), equals(first(outputs('BuscarAnterior')?['body/value'])?['SEGUIDO'], true)), 'Seguida', coalesce(first(outputs('BuscarAnterior')?['body/value'])?['field_26']?['Value'], 'Pendiente')), if(empty(first(outputs('BuscarAnterior')?['body/value'])?['field_27']), '', concat(' · ', first(outputs('BuscarAnterior')?['body/value'])?['field_27']))), if(empty(first(outputs('BuscarAnterior')?['body/value'])?['PASO_ANTERIOR']), '', concat(decodeUriComponent('%0A'), first(outputs('BuscarAnterior')?['body/value'])?['PASO_ANTERIOR']))))
```
Toma la línea del paso anterior y le añade debajo lo que ese paso ya tenía como "pasos anteriores". Así se encadena PLO → OCT1 → OCT2.

No hace falta cambiar nada más: la huella ya incluye TextoAnterior, así que las OQ afectadas se actualizan solas.

**Guardar → Probar → Manualmente → Ejecutar.** Para una OQ con 3 pasos (PLO, OCT1, OCT2), el paso 2 tendrá la cadena completa tras **dos ejecuciones** del flujo, porque cada ejecución sube un nivel. Con la ejecución automática diaria se completa sola.

## 2. Tarjetas
Pega de nuevo `TARJETAS_PEGAR_ESTA.json` en cada vista. El cuadro se llama ahora **PASOS ANTERIORES**, muestra una línea por paso y toma el color del paso más reciente. El enlace "↗ abrir el último" abre el paso inmediatamente anterior.
