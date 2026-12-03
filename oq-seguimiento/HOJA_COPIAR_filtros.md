# Hoja para copiar — filtros por paso (Preparación / Confección / Terminación) y por taller

## 1. Nueva columna en OQ_Agenda
**+ Agregar columna → Elección** → nombre `PASOS`
- Opciones: `Preparación`, `Confección`, `Terminación`
- **Más opciones → Permitir selecciones múltiples: Sí**
- Valor predeterminado: vacío → Guardar.

## 2. Flujo: nueva acción `PasosOQ`
En el bucle **CadaOQ**, debajo de **TextoAnterior** y **encima de HuellaNueva** → **+ → Compose** → renombrar `PasosOQ`.
**Inputs** → fx → pegar:
```
json(concat('[', replace(replace(concat(if(contains(createArray('', '-', 'ras'), toLower(trim(coalesce(items('CadaOQ')?['PREPARACION'], '')))), '', '{"Value":"Preparación"},'), if(contains(createArray('', '-', 'ras'), toLower(trim(coalesce(items('CadaOQ')?['CONFECCION'], '')))), '', '{"Value":"Confección"},'), if(contains(createArray('', '-', 'ras'), toLower(trim(coalesce(items('CadaOQ')?['TERMINACION'], '')))), '', '{"Value":"Terminación"},'), '#'), ',#', ''), '#', ''), ']'))
```

## 3. HuellaNueva
Abrir la expresión de **HuellaNueva** y cambiar el principio `'v3|'` por:
```
'v4|', string(outputs('PasosOQ')), '|'
```
(Así se reescriben todas una vez y, en adelante, si cambian los pasos también se actualiza.)

## 4. CrearOQ y ActualizarOQ
Si no aparece el campo PASOS: en *List Name* elige otra lista y vuelve a OQ_Agenda.
En el campo **PASOS** pulsa el icono **Switch to input entire array** (⇄ / "T") → fx → pegar:
```
outputs('PasosOQ')
```

## 5. Guardar y probar
Save → Publish → Test → Manually. Todas pasan por ActualizarOQ (huella v4). Comprobar en la lista que PASOS se rellena.

## 6. Cómo filtra cada taller
**En la lista** (Agenda semanal / Pendientes): icono de embudo arriba a la derecha → **Panel de filtros**.
- La primera vez: **Editar panel de filtros** → activar **Taller** y **PASOS**.
- Marcar por ejemplo *Terminación* y/o *OCT2*. Se puede guardar como vista: ⌄ → **Guardar vista como** → "Terminación".

**Vistas fijas (recomendado, una por grupo):** copiar Agenda semanal → *Guardar como* "Agenda Terminación" →
Editar vista → Filtro: añadir `Y  PASOS  es igual a  Terminación`. Igual para Confección, Preparación,
o por taller: `Taller  contiene  OCT2`.

**Botones en la página:** cada botón de Accesos puede abrir la lista ya filtrada añadiendo al enlace de la vista:
- por paso: `?FilterField1=PASOS&FilterValue1=Terminación&FilterType1=MultiChoice`
- por taller: `?FilterField1=field_10&FilterValue1=OCT2`
- los dos: `?FilterField1=PASOS&FilterValue1=Terminación&FilterType1=MultiChoice&FilterField2=field_10&FilterValue2=OCT2`
