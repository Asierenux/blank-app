# Hoja para copiar — "Seguido por" con el nombre de la persona

## 1. Lista OQ_Agenda: columna nueva
**+ Agregar columna → Persona** (o *Más… → Persona o grupo*).
- Nombre: `SEGUIDO_POR_P`. Escríbelo así primero, porque es el nombre interno.
- Permitir varias selecciones: **No**. Mostrar: **Nombre**.
- Opcional: *Elegir de* → un grupo, por ejemplo "Seguidores OQ", para que no salga toda la empresa.
- Guarda y después cambia el nombre visible a **Seguido por (persona)**.

La columna antigua "Seguido por" **no se borra**: guarda lo que ya estaba escrito. Si quieres, ocúltala del formulario.

## 2. Vistas
En las vistas con tarjetas (Agenda semanal, Pendientes): **Editar vista actual** → marca **SEGUIDO_POR_P** (puede aparecer como "Seguido por (persona)").

## 3. Formatos (volver a pegar)
| Dónde | Archivo |
|---|---|
| Formato de la vista | `sharepoint/formato_estilo_app.json` o `formato_estilo_app_ancho.json` |
| Formulario → Cuerpo | `sharepoint/formulario_cuerpo.json` (o `formulario_cuerpo_ficha.json`) |
| Formulario → Pie de página | `sharepoint/formulario_pie.json` |
| Formulario → Encabezado (si usas la ficha) | `sharepoint/formulario_cabecera_ficha.json` |

Las tarjetas muestran la persona elegida. Si la columna nueva está vacía (seguimientos antiguos), muestran el texto antiguo.

## 4. Dataiku
Sustituye `backend.py` por el nuevo y pulsa **Guardar** (el backend se reinicia). La app lee "Seguido por (persona)" y, si está vacía, "Seguido por".

Comprobación: en **Datasets → oq_agenda_sp → Settings → Schema → Reload/Detect** debe aparecer la columna nueva. Si el nombre de la persona sale raro en la app (un número o un texto con llaves), mándame una captura y lo ajusto.
