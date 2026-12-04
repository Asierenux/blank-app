# Agenda OQ en Dataiku — guía de montaje

Opción 2 de la agenda: misma información que en SharePoint, pero con pantalla a medida (estilo app de CAB).
Todo se monta dentro de un proyecto de Dataiku, **sin pedir nada a IT**.

```
OQ_BBDD.xlsm ──► carpeta oq_excel ──► receta preparar_oq ──► dataset oq_agenda ──┐
                                                                                 ├──► webapp "Agenda OQ"
                         carpeta oq_seguimiento (seguimiento.csv, historial.csv) ◄┘   (lee y guarda)
                         carpeta oq_recursos (logo y fuentes de marca)
```

| Archivo de esta carpeta | Dónde va en Dataiku |
|---|---|
| `receta_preparar_oq.py` | Receta Python *preparar_oq* |
| `carga_inicial_seguimiento.py` | Notebook Python (se ejecuta una vez) |
| `webapp/body.html` | Webapp → pestaña **HTML** |
| `webapp/style.css` | Webapp → pestaña **CSS** |
| `webapp/app.js` | Webapp → pestaña **JS** |
| `webapp/backend.py` | Webapp → pestaña **Python** |

---

## 1. Proyecto y carpetas (5 min)
1. **+ New project → Blank project** → nombre `AGENDA_OQ`.
2. En el Flow: **+ Dataset → Folder** (carpeta gestionada) tres veces, con estos nombres exactos:
   - `oq_excel` → sube aquí **OQ_BBDD.xlsm** (*Add a file*).
   - `oq_seguimiento` → vacía (aquí se guarda lo que rellenan los talleres).
   - `oq_recursos` → sube `logo_michelin_blanco.png`, `BIB-Bold.ttf`, `NotoSans-Regular.ttf`, `NotoSans-Bold.ttf`
     (están en el zip de fuentes y en el de herramientas Michelin). Si no los subes, la app funciona igual con letra estándar.

## 2. Receta que lee el Excel (5 min)
1. Selecciona la carpeta `oq_excel` → **Actions → Python** (receta de código).
2. **Output → + Add → New dataset** → nombre `oq_agenda` → *Create recipe*.
3. Borra el código de ejemplo y pega **todo** `receta_preparar_oq.py` → **Run**.
4. Comprueba que `oq_agenda` tiene una fila por ejecución (OQ + fecha + taller).

Opcional: *Project → Variables* → `{"oq_desde": "2026-01-01"}` para cambiar desde qué fecha se cargan OQ.
Si al ejecutar sale un error de `openpyxl`, cambia el *code env* de la receta a uno que lo tenga (o pide que lo añadan).

## 3. Carga inicial del seguimiento (2 min, una sola vez)
Para no empezar con todo "vencido":
- **Con lo de SharePoint:** en la lista *OQ_Agenda* → **Exportar → CSV**, y sube el archivo a `oq_excel` con nombre que empiece por `OQ_Agenda`.
- **Sin exportación:** no hagas nada; marcará como seguidas las anteriores a `FECHA_CORTE` (edítala en el script).

Luego: **Notebooks → + New → Python** → pega `carga_inicial_seguimiento.py` → ejecutar. Dice cuántas OQ ha añadido.

## 4. Webapp (10 min)
1. **Code (</>) → Webapps → + New webapp → Code webapp → Standard (HTML/CSS/JS + Python)** → *Starter code: vacío* → nombre `Agenda OQ`.
2. Pega cada archivo en su pestaña (tabla de arriba). En **JS** borra lo que venga por defecto.
3. Pestaña **Settings**:
   - Activa **Enable backend** y **Auto-start backend**.
   - *Run backend as*: un usuario con permiso de escritura en el proyecto (tú mismo vale).
4. **Save** → la vista previa carga la agenda.

## 5. Actualizar los datos del Excel
- **Manual (lo que tenemos ya):** sube el OQ_BBDD.xlsm nuevo a `oq_excel` (reemplaza el anterior) y vuelve a ejecutar la receta,
  o crea un **Scenario** con *Trigger: dataset changed* sobre `oq_excel` y *Step: build oq_agenda*.
- **Automático (si se habilita):** si Dataiku tiene conexión a SharePoint/OneDrive, cambia la carpeta `oq_excel` para que apunte
  a la ubicación del Excel y programa el escenario cada 2 horas. El resto no cambia.

La webapp recarga los datos cada 5 minutos (o al reiniciar el backend).

## 6. Dar acceso a los talleres
- *Project → Permissions*: los usuarios necesitan **Read dashboards** si les das la app dentro de un dashboard,
  o **Read project content** si abren la webapp directamente. Comprueba con un usuario de taller que la ve.
  Lo que guardan lo escribe el backend con el usuario de *Run backend as*, y queda registrado con su login en `historial.csv`.
- Para que tengan un enlace directo: publica la webapp en un **Dashboard** del proyecto o comparte la URL de la webapp ("View").
- También se puede incrustar en la página de SharePoint con **Insertar (Embed)** si el sitio permite el dominio de Dataiku.

## 7. Análisis
- Pestaña **Análisis** de la propia app: % seguidas, vencidas y % éxito por taller.
- Para más: en el Flow, sobre `oq_seguimiento` → **Create dataset** (Files in folder → `seguimiento.csv`) y haz un *Join* con `oq_agenda`.
  Con eso puedes montar gráficos y un dashboard en Dataiku, o exportarlo a Excel.

## Qué hace la app
- **Semana**: OQ agrupadas por día, con ‹ Anterior / Esta semana / Siguiente ›.
- **Pendientes**: vencidas sin seguir. **Buscar**: por número, motivo, solicitante o código. **Análisis**: KPIs por taller.
- Filtros por **taller** (OCT1, OCT2, OCT3, EXT) y **paso** (Preparación, Confección, Terminación); cada usuario los mantiene.
- Tarjetas con color de taller, pasos, comentario del taller y **paso anterior**.
- Al pulsar una OQ: ficha con **¿Seguido?**, **fecha real** (botones Hoy/Ayer), **Resultado**, **Comentarios** y **Seguido por**,
  y a la derecha todas las tareas de la OQ. Cada guardado queda en el historial (quién y cuándo).
