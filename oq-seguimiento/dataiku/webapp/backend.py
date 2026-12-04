# -*- coding: utf-8 -*-
"""
Webapp "Agenda OQ" - pestaña Python (backend Flask).

Usa:
  dataset  "oq_agenda"      -> lo genera la receta preparar_oq desde el Excel (solo lectura)
  carpeta  "oq_seguimiento" -> aquí se guarda lo que rellenan los talleres:
                                 seguimiento.csv  (estado actual, una fila por AGENDA_ID)
                                 historial.csv    (cada guardado, con quién y cuándo)
  carpeta  "oq_recursos"    -> logo y fuentes de marca (logo_michelin_blanco.png, BIB-Bold.ttf,
                               NotoSans-Regular.ttf, NotoSans-Bold.ttf). Opcional.
"""
import io
import json
import threading
import time
from datetime import date, datetime

import dataiku
import pandas as pd
from flask import Response, request

DATASET_AGENDA = "oq_agenda"
CARPETA_SEGUIMIENTO = "oq_seguimiento"
CARPETA_RECURSOS = "oq_recursos"
SEG_CSV = "seguimiento.csv"
HIST_CSV = "historial.csv"
COLS_SEG = ["AGENDA_ID", "SEGUIDO", "FECHA_SEGUIMIENTO", "SEGUIDO_POR", "RESULTADO", "COMENTARIOS",
            "ACTUALIZADO_POR", "ACTUALIZADO_EN"]
RESULTADOS = ["Pendiente", "Éxito", "Parcial", "No éxito", "Anulada"]
REFRESCO_SEG = 300  # segundos que se cachea el dataset de agenda

_lock = threading.Lock()
_cache = {"agenda": None, "t": 0}


# ------------------------------------------------------------------ utilidades
def _json(obj, status=200):
    return Response(json.dumps(obj, ensure_ascii=False, default=str), status=status,
                    mimetype="application/json")


def _usuario():
    """Login y nombre del usuario de Dataiku que está usando la webapp."""
    login, nombre = "", ""
    try:
        client = dataiku.api_client()
        info = client.get_auth_info_from_browser_headers(dict(request.headers))
        login = info.get("authIdentifier", "") or ""
        nombre = login
        try:
            raw = client.get_user(login).get_settings().get_raw()
            nombre = raw.get("displayName") or login
        except Exception:
            pass  # sin permisos de admin no se puede leer el nombre: se usa el login
    except Exception:
        pass
    return login, nombre


def _leer_csv(carpeta, ruta, columnas):
    try:
        with carpeta.get_download_stream(ruta) as s:
            df = pd.read_csv(io.BytesIO(s.read()), dtype=str, keep_default_na=False)
        for c in columnas:
            if c not in df.columns:
                df[c] = ""
        return df[columnas]
    except Exception:
        return pd.DataFrame(columns=columnas)


def _escribir_csv(carpeta, ruta, df):
    carpeta.upload_data(ruta, df.to_csv(index=False).encode("utf-8"))


def _agenda():
    if _cache["agenda"] is None or time.time() - _cache["t"] > REFRESCO_SEG:
        df = dataiku.Dataset(DATASET_AGENDA).get_dataframe(infer_with_pandas=False)
        df = df.astype(str).replace({"nan": "", "None": "", "NaT": ""})
        _cache["agenda"], _cache["t"] = df, time.time()
    return _cache["agenda"].copy()


def _seguimiento():
    return _leer_csv(dataiku.Folder(CARPETA_SEGUIMIENTO), SEG_CSV, COLS_SEG)


def _estado(fila, hoy):
    res = fila.get("RESULTADO") or "Pendiente"
    if res in ("Éxito", "Parcial", "No éxito", "Anulada"):
        return res
    if fila.get("SEGUIDO") == "Sí":
        return "Seguida"
    f = fila.get("FECHA_PREVISTA") or ""
    if f and f < hoy:
        return "Vencida"
    return "Pendiente"


def _datos():
    agenda = _agenda()
    seg = _seguimiento().set_index("AGENDA_ID")
    hoy = date.today().isoformat()
    filas = []
    for r in agenda.to_dict("records"):
        s = seg.loc[r["AGENDA_ID"]].to_dict() if r["AGENDA_ID"] in seg.index else {}
        r["SEGUIDO"] = s.get("SEGUIDO") or "No"
        r["FECHA_SEGUIMIENTO"] = s.get("FECHA_SEGUIMIENTO", "")
        r["SEGUIDO_POR"] = s.get("SEGUIDO_POR", "")
        r["RESULTADO"] = s.get("RESULTADO") or "Pendiente"
        r["COMENTARIOS"] = s.get("COMENTARIOS", "")
        r["ACTUALIZADO_POR"] = s.get("ACTUALIZADO_POR", "")
        r["ACTUALIZADO_EN"] = s.get("ACTUALIZADO_EN", "")
        r["ESTADO"] = _estado(r, hoy)
        filas.append(r)
    # paso anterior: la ejecución anterior de la misma OQ
    por_id = {f["AGENDA_ID"]: f for f in filas}
    for f in filas:
        n = int(float(f.get("N_EJECUCION") or 1))
        prev = por_id.get(f"{f['OQ_ID']}#{n - 1}") if n > 1 else None
        if prev:
            txt = f"{prev['TALLER'] or '—'} · {prev['ESTADO']}"
            if prev["COMENTARIOS"]:
                txt += " · " + prev["COMENTARIOS"]
            f["PASO_ANTERIOR"] = txt
        else:
            f["PASO_ANTERIOR"] = ""
    return filas


# ------------------------------------------------------------------ rutas
@app.route("/api/datos")
def api_datos():
    login, nombre = _usuario()
    return _json({"hoy": date.today().isoformat(), "usuario": {"login": login, "nombre": nombre},
                  "resultados": RESULTADOS, "filas": _datos()})


@app.route("/api/seguimiento", methods=["POST"])
def api_guardar():
    d = request.get_json(force=True) or {}
    aid = str(d.get("AGENDA_ID", "")).strip()
    if not aid or aid not in set(_agenda()["AGENDA_ID"]):
        return _json({"error": "OQ no encontrada"}, 400)
    res = d.get("RESULTADO") or "Pendiente"
    if res not in RESULTADOS:
        return _json({"error": "Resultado no válido"}, 400)
    login, nombre = _usuario()
    fila = {
        "AGENDA_ID": aid,
        "SEGUIDO": "Sí" if d.get("SEGUIDO") in (True, "Sí", "true", 1) else "No",
        "FECHA_SEGUIMIENTO": str(d.get("FECHA_SEGUIMIENTO") or "")[:10],
        "SEGUIDO_POR": str(d.get("SEGUIDO_POR") or nombre)[:200],
        "RESULTADO": res,
        "COMENTARIOS": str(d.get("COMENTARIOS") or "")[:4000],
        "ACTUALIZADO_POR": login or nombre,
        "ACTUALIZADO_EN": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    carpeta = dataiku.Folder(CARPETA_SEGUIMIENTO)
    with _lock:
        seg = _leer_csv(carpeta, SEG_CSV, COLS_SEG)
        seg = seg[seg["AGENDA_ID"] != aid]
        seg = pd.concat([seg, pd.DataFrame([fila])], ignore_index=True)
        _escribir_csv(carpeta, SEG_CSV, seg)
        hist = _leer_csv(carpeta, HIST_CSV, COLS_SEG)
        hist = pd.concat([hist, pd.DataFrame([fila])], ignore_index=True)
        _escribir_csv(carpeta, HIST_CSV, hist)
    return _json({"ok": True, "fila": fila})


@app.route("/api/recargar", methods=["POST"])
def api_recargar():
    _cache["agenda"] = None
    return _json({"ok": True})


@app.route("/recurso/<path:nombre>")
def recurso(nombre):
    tipos = {".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf", ".otf": "font/otf",
             ".woff2": "font/woff2", ".jpg": "image/jpeg"}
    ext = nombre[nombre.rfind("."):].lower() if "." in nombre else ""
    if "/" in nombre or ".." in nombre or ext not in tipos:
        return Response("no", status=404)
    try:
        with dataiku.Folder(CARPETA_RECURSOS).get_download_stream(nombre) as s:
            datos = s.read()
    except Exception:
        return Response("no", status=404)
    resp = Response(datos, mimetype=tipos[ext])
    resp.headers["Cache-Control"] = "max-age=86400"
    return resp
