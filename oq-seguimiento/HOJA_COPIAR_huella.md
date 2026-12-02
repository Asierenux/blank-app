# Hoja para copiar — "solo actualizar si cambió"

## 0. En la lista OQ_Agenda (SharePoint)
**+ Agregar columna → Varias líneas de texto** → nombre: `HUELLA` → Guardar.

## Cómo tiene que quedar el bucle CadaOQ al final
```
CadaOQ
 ├─ BuscarOQ            (ya existe, no tocar)
 ├─ BuscarAnterior      (ya existe, no tocar)
 ├─ TextoAnterior       ← NUEVA (Compose)
 ├─ HuellaNueva         ← NUEVA (Compose)
 └─ Condition           (ya existe, no tocar)
     ├─ True:  CrearOQ          ← cambiar 2 campos
     └─ False: Condition 2      ← NUEVA
                 └─ True: ActualizarOQ   ← mover aquí y cambiar 2 campos
```

## 1. Nueva acción `TextoAnterior`
Debajo de **BuscarAnterior** → **+ → Add an action → Compose** → renombrar `TextoAnterior`.
**Inputs** → fx → pegar:
```
if(equals(length(outputs('BuscarAnterior')?['body/value']), 0), '', concat(first(outputs('BuscarAnterior')?['body/value'])?['field_10'], ' · ', if(and(equals(coalesce(first(outputs('BuscarAnterior')?['body/value'])?['field_26']?['Value'], 'Pendiente'), 'Pendiente'), equals(first(outputs('BuscarAnterior')?['body/value'])?['SEGUIDO'], true)), 'Seguida', coalesce(first(outputs('BuscarAnterior')?['body/value'])?['field_26']?['Value'], 'Pendiente')), if(empty(first(outputs('BuscarAnterior')?['body/value'])?['field_27']), '', concat(' · ', first(outputs('BuscarAnterior')?['body/value'])?['field_27']))))
```

## 2. Nueva acción `HuellaNueva`
Debajo de **TextoAnterior** → **+ → Add an action → Compose** → renombrar `HuellaNueva`.
**Inputs** → fx → pegar:
```
concat(items('CadaOQ')?['FECHA_PREVISTA'], '|', items('CadaOQ')?['DONDE'], '|', items('CadaOQ')?['MOTIVO'], '|', items('CadaOQ')?['TAREAS_TALLER'], '|', items('CadaOQ')?['TAREAS_FP_DM'], '|', items('CadaOQ')?['REFERENCIA'], '|', items('CadaOQ')?['DURACION'], '|', string(items('CadaOQ')?['ES_ULTIMA_VERSION']), '|', items('CadaOQ')?['TIPO_FECHA'], '|', items('CadaOQ')?['FECHA_TEXTO_ORIGINAL'], '|', outputs('TextoAnterior'))
```

## 3. CrearOQ (rama True de la Condition)
Si no ves el campo HUELLA: en *List Name* elige otra lista y vuelve a OQ_Agenda (revisa luego que los demás campos siguen rellenos).

| Campo | Quitar lo que haya (✕) y poner con fx |
|---|---|
| PASO_ANTERIOR | `outputs('TextoAnterior')` |
| HUELLA | `outputs('HuellaNueva')` |

## 4. Nueva condición en la rama False
En la rama **False**, encima de **ActualizarOQ** → **+ → Add an action → Condition**:

| | |
|---|---|
| Izquierda (fx) | `first(outputs('BuscarOQ')?['body/value'])?['HUELLA']` |
| Operador | **is not equal to** |
| Derecha (fx) | `outputs('HuellaNueva')` |

Después **arrastra ActualizarOQ** dentro de la rama **True** de esta nueva condición. La rama False de esta condición queda vacía.

## 5. ActualizarOQ
| Campo | Quitar lo que haya (✕) y poner con fx |
|---|---|
| PASO_ANTERIOR | `outputs('TextoAnterior')` |
| HUELLA | `outputs('HuellaNueva')` |

## 6. Guardar y probar
**Save draft → Publish → Test → Manually → Run flow** dos veces:
- 1ª: todas las OQ pasan por ActualizarOQ (aún no tenían huella).
- 2ª: ActualizarOQ sale con ⊖ (no se ejecuta) porque nada ha cambiado. ✔
