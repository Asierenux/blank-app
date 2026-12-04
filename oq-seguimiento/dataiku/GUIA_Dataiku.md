# Agenda OQ en Dataiku — guía de montaje (leyendo la lista de SharePoint)

Opción 2 de la agenda: la misma lista **OQ_Agenda** que alimenta la página de SharePoint, vista con una webapp de
Dataiku a medida (estilo app de CAB). Los datos llegan solos: el flujo de Power Automate actualiza la lista cada 2 horas.

```
Excel ──(flujo cada 2 h)──► Lista OQ_Agenda ──► página SharePoint            (opción 1)
                                            └──► dataset oq_agenda_sp ──► webapp Dataiku   (opción 2)
                                                 carpeta oq_seguimiento ◄──┘ (lo que se guarda desde la webapp)
```

| Archivo de esta carpeta | Dónde va en Dataiku |
|---|---|
| `webapp/body.html` | Webapp → pestaña **HTML** |
| `webapp/style.css` | Webapp → pestaña **CSS** |
| `webapp/app.js` | Webapp → pestaña **JS** |
| `webapp/backend.py` | Webapp → pestaña **Python** |
| `receta_preparar_oq.py`, `carga_inicial_seguimiento.py` | Solo para el plan B (leer el Excel subido a mano). Con SharePoint no hacen falta. |

## 1. Dataset sobre la lista (ya hecho)
**+ Dataset → SharePoint List** → conexión de SharePoint → *Site*: Ordenes de Calidad → *List*: OQ_Agenda → nombre `oq_agenda_sp`.

> ⚠️ **Solo lectura.** No pongas nunca `oq_agenda_sp` como salida de una receta ni lo "construyas" en modo overwrite:
> al escribir, Dataiku **borra y rehace la lista entera**, y se rompería la lista, el flujo y la página de SharePoint.

## 2. Carpetas
En el Flow, **+ Dataset → Folder** (nombres exactos):
- `oq_seguimiento` → vacía. Aquí guarda la webapp lo que rellenan los talleres en cada paso (`seguimiento.csv` y `historial.csv`)
  y el **resultado final de cada OQ** que pone el emisor (`cierre.csv` y `cierre_historial.csv`).
- `oq_recursos` → sube `logo_michelin_blanco.png`, `BIB-Bold.ttf`, `NotoSans-Regular.ttf`, `NotoSans-Bold.ttf`. El fondo de la cabecera (zigzag + "M", como en CAB) ya va dentro del CSS; para que sea idéntico, descarga `patron.webp` de la carpeta de la app de CAB y súbelo aquí con ese mismo nombre. Opcional.

Si creaste antes `oq_excel`, la receta y `oq_agenda` (plan B), puedes borrarlos.

## 3. Webapp
1. **Code (</>) → Webapps → + New webapp → Code webapp → Standard (HTML/CSS/JS + Python)** → vacía → nombre `Agenda OQ`.
2. Pega cada archivo en su pestaña. En **JS** y **Python** borra antes lo que venga por defecto.
3. **Settings**: activa **Enable backend** y **Auto-start backend**. *Run backend as*: un usuario con permiso de escritura en el proyecto.
4. **Save** → la vista previa carga la agenda.

## 4. Cómo se combinan SharePoint y Dataiku
- La webapp muestra lo que hay en la lista, **incluido lo ya rellenado en SharePoint** (¿Seguido?, Resultado, Comentarios…).
- Lo que se guarda desde la webapp queda en `oq_seguimiento` y **manda sobre lo de SharePoint** en la webapp.
- De momento **no se escribe de vuelta en la lista**: lo guardado en Dataiku no se ve en la página de SharePoint.
- La lectura de la lista se refresca cada 2 minutos.

## 4b. Resultado final de la OQ
- Cada paso (taller) registra su seguimiento, resultado y comentario en la ficha (bloque 1).
- El bloque 3 de la ficha muestra el **recorrido completo** de la OQ (todos sus pasos y comentarios) y el **resultado final**:
  resultado (Éxito / Parcial / No éxito / Anulada), decisión y conclusión. Lo cierra el emisor; vale para todas las versiones de la OQ.
- En las tarjetas aparece la etiqueta **FINAL · resultado** y en *Análisis* hay «Resultado final de las OQ», «Decisiones» y «Pendientes de cierre».

## 5. Dar acceso a los talleres
- *Project → Permissions*: **Read dashboards** si les das la app dentro de un dashboard, o **Read project content**
  si abren la webapp directamente. Comprueba con un usuario de taller.
- Cada guardado queda en `historial.csv` con el login de quien lo hizo y la hora.

## 6. Análisis
- Pestaña **Análisis** de la app: % seguidas, vencidas y % éxito por taller.
- En el Flow: sobre `oq_seguimiento` → **Create dataset** (`seguimiento.csv`) y *Join* con `oq_agenda_sp` por `Title` = `AGENDA_ID`.
