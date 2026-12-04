# -*- coding: utf-8 -*-
"""
CARGA INICIAL del seguimiento (ejecutar UNA vez, en un notebook Python de Dataiku).

Opción A - traer lo ya rellenado en SharePoint:
    En la lista OQ_Agenda: Exportar -> Exportar a CSV. Sube ese CSV a la carpeta "oq_excel"
    con un nombre que empiece por "OQ_Agenda" (p. ej. OQ_Agenda.csv).
Opción B - si no hay exportación: marca como seguidas todas las OQ con fecha prevista
    anterior a FECHA_CORTE (lo mismo que se hizo en bloque en SharePoint).

No borra nada que ya se haya guardado desde la webapp: solo añade las OQ que aún no tienen seguimiento.
"""
import io
from datetime import datetime

import dataiku
import pandas as pd

FECHA_CORTE = "2026-12-03"     # opción B: anteriores a esta fecha -> Seguido = Sí
COLS = ["AGENDA_ID", "SEGUIDO", "FECHA_SEGUIMIENTO", "SEGUIDO_POR", "RESULTADO", "COMENTARIOS",
        "ACTUALIZADO_POR", "ACTUALIZADO_EN"]
RESULTADOS = {"Pendiente", "Éxito", "Parcial", "No éxito", "Anulada"}

excel = dataiku.Folder("oq_excel")
seg_folder = dataiku.Folder("oq_seguimiento")
agenda = dataiku.Dataset("oq_agenda").get_dataframe()
ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def leer(folder, ruta):
    with folder.get_download_stream(ruta) as s:
        b = io.BytesIO(s.read())
    if ruta.lower().endswith(".csv"):
        for enc in ("utf-8-sig", "latin-1"):
            try:
                b.seek(0)
                return pd.read_csv(b, dtype=str, keep_default_na=False, sep=None, engine="python", encoding=enc)
            except Exception:
                pass
    return pd.read_excel(b, dtype=str).fillna("")


# seguimiento ya existente (lo que se haya guardado desde la webapp)
try:
    actual = leer(seg_folder, "seguimiento.csv")
except Exception:
    actual = pd.DataFrame(columns=COLS)

export = [p for p in excel.list_paths_in_partition() if p.split("/")[-1].lower().startswith("oq_agenda")]
if export:
    sp = leer(excel, export[0])
    col = lambda *n: next((c for c in sp.columns if c.strip().lower() in [x.lower() for x in n]), None)
    c_id, c_seg = col("Title", "Título", "AGENDA_ID"), col("¿Seguido?", "SEGUIDO", "Seguido")
    c_res, c_com = col("Resultado", "field_26"), col("Comentarios", "field_27")
    c_por, c_fec = col("Seguido por", "SEGUIDO_POR"), col("Fecha de seguimiento", "field_28")
    nuevo = pd.DataFrame({
        "AGENDA_ID": sp[c_id].str.strip(),
        "SEGUIDO": sp[c_seg].map(lambda v: "Sí" if str(v).strip().lower() in ("sí", "si", "yes", "true", "1") else "No") if c_seg else "No",
        "FECHA_SEGUIMIENTO": pd.to_datetime(sp[c_fec], errors="coerce", dayfirst=True).dt.strftime("%Y-%m-%d").fillna("") if c_fec else "",
        "SEGUIDO_POR": sp[c_por] if c_por else "",
        "RESULTADO": sp[c_res].map(lambda v: v if v in RESULTADOS else "Pendiente") if c_res else "Pendiente",
        "COMENTARIOS": sp[c_com] if c_com else "",
    })
    nuevo = nuevo[(nuevo["SEGUIDO"] == "Sí") | (nuevo["RESULTADO"] != "Pendiente") | (nuevo["COMENTARIOS"] != "")]
    origen = "exportación de SharePoint (" + export[0] + ")"
else:
    viejas = agenda[(agenda["FECHA_PREVISTA"] != "") & (agenda["FECHA_PREVISTA"] < FECHA_CORTE)]
    nuevo = pd.DataFrame({"AGENDA_ID": viejas["AGENDA_ID"], "SEGUIDO": "Sí", "FECHA_SEGUIMIENTO": "",
                          "SEGUIDO_POR": "", "RESULTADO": "Pendiente", "COMENTARIOS": ""})
    origen = "marcado en bloque anterior a " + FECHA_CORTE

nuevo["ACTUALIZADO_POR"], nuevo["ACTUALIZADO_EN"] = "carga inicial", ahora
nuevo = nuevo[nuevo["AGENDA_ID"].isin(agenda["AGENDA_ID"]) & ~nuevo["AGENDA_ID"].isin(actual["AGENDA_ID"])]
final = pd.concat([actual[COLS] if len(actual) else pd.DataFrame(columns=COLS), nuevo[COLS]], ignore_index=True)
seg_folder.upload_data("seguimiento.csv", final.to_csv(index=False).encode("utf-8"))
print(f"Origen: {origen}. Añadidas {len(nuevo)} OQ. Total con seguimiento: {len(final)}.")
