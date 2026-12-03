# Hoja para copiar — rellenar sola la Fecha de seguimiento y Seguido por

Flujo nuevo: cuando alguien marca **¿Seguido? = Sí** y la Fecha de seguimiento está vacía,
pone la fecha de hoy y, si Seguido por está vacío, el nombre de quien lo marcó.

## 1. Crear el flujo
Power Automate → **+ Crear → Flujo de nube automatizado** → nombre `Fecha de seguimiento OQ`
→ desencadenador **When an item is created or modified** (SharePoint) → Crear.
- Site Address: Ordenes de Calidad
- List Name: OQ_Agenda

## 2. Condición de activación (para que solo se ejecute cuando toca)
En el desencadenador → **Settings** → **Trigger conditions** → **+ Add** → pegar:
```
@and(equals(triggerOutputs()?['body/SEGUIDO'], true), empty(triggerOutputs()?['body/field_28']), greaterOrEquals(ticks(coalesce(triggerOutputs()?['body/field_6'], '1900-01-01')), ticks('2026-12-03T00:00:00Z')))
```
La última parte evita poner la fecha de hoy a las OQ antiguas marcadas en bloque.

## 3. Acción Update item
**+ → Update item** (SharePoint):
- Site Address: Ordenes de Calidad · List Name: OQ_Agenda
- **Id** (fx): `triggerOutputs()?['body/ID']`
- **Title** (fx): `triggerOutputs()?['body/Title']`
- **Fecha de seguimiento** (fx): `formatDateTime(convertFromUtc(utcNow(), 'Romance Standard Time'), 'yyyy-MM-dd')`
- **Seguido por** (fx): `if(empty(triggerOutputs()?['body/SEGUIDO_POR']), triggerOutputs()?['body/Editor/DisplayName'], triggerOutputs()?['body/SEGUIDO_POR'])`
- El resto de campos, vacíos.

## 4. Guardar y probar
Save → abrir una OQ de hoy o futura → marcar ¿Seguido? = Sí → Guardar.
En menos de 1–2 minutos aparecen Fecha de seguimiento (hoy) y Seguido por.

No hay bucle: al actualizar, la fecha ya no está vacía y la condición deja de cumplirse.
