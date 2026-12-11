# -*- coding: utf-8 -*-
"""
Webapp "Agenda OQ" - pestaña Python (backend Flask).

Usa:
  dataset  "oq_agenda_sp"   -> la lista OQ_Agenda de SharePoint (conexión nativa). SOLO SE LEE, nunca se escribe:
                               escribir en un dataset de lista SharePoint borra y rehace la lista entera.
  carpeta  "oq_seguimiento" -> aquí se guarda lo que rellenan los talleres:
                                 seguimiento.csv  (estado actual, una fila por AGENDA_ID)
                                 historial.csv    (cada guardado, con quién y cuándo)
                                 cierre.csv       (resultado final de cada OQ, una fila por OQ, lo pone el emisor)
                                 cierre_historial.csv
  carpeta  "oq_recursos"    -> logo y fuentes de marca (logo_michelin_blanco.png, BIB-Bold.ttf,
                               NotoSans-Regular.ttf, NotoSans-Bold.ttf). Opcional.
"""
import io
import json
import logging
import threading
import time
import unicodedata
from datetime import date, datetime

import dataiku
import pandas as pd
from flask import Response, request

DATASET_AGENDA = "oq_agenda_sp"   # dataset de Dataiku sobre la lista de SharePoint OQ_Agenda (SOLO LECTURA)
ZONA = "Europe/Madrid"
CARPETA_SEGUIMIENTO = "oq_seguimiento"
CARPETA_RECURSOS = "oq_recursos"
SEG_CSV = "seguimiento.csv"
HIST_CSV = "historial.csv"
COLS_SEG = ["AGENDA_ID", "SEGUIDO", "FECHA_SEGUIMIENTO", "SEGUIDO_POR", "RESULTADO", "COMENTARIOS",
            "ACTUALIZADO_POR", "ACTUALIZADO_EN"]
RESULTADOS = ["Pendiente", "Éxito", "Parcial", "No éxito", "Anulada"]
# resultado final de la OQ completa (todas sus ejecuciones / pasos), lo cierra el emisor
CIERRE_CSV = "cierre.csv"
CIERRE_HIST_CSV = "cierre_historial.csv"
COLS_CIERRE = ["OQ", "RESULTADO_FINAL", "DECISION", "CONCLUSION", "FECHA_CIERRE", "CERRADO_POR",
               "ACTUALIZADO_POR", "ACTUALIZADO_EN"]
RESULTADOS_FINALES = ["Éxito", "Parcial", "No éxito", "Anulada"]
DECISIONES = ["Generalizar / aplicar", "Repetir con cambios", "Seguir en observación", "Descartar", "Otra"]
REFRESCO_SEG = 120  # segundos que se cachea la lectura de SharePoint

_lock = threading.Lock()
_cache = {"agenda": None, "t": 0, "error": "", "leyendo": False, "seg_lectura": None}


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


# columnas de la lista de SharePoint -> nombres que usa la app (se comparan sin tildes, mayúsculas ni espacios)
MAPA = {
    "AGENDA_ID": ["title", "titulo", "agendaid"],
    "OQ_ID": ["oq", "oqid"],
    "OQ_NUMERO": ["oqnumero"], "OQ_VERSION": ["oqversion"], "N_EJECUCION": ["nejecucion"],
    "FECHA_PREVISTA": ["fechaprevista", "field6"],
    "TIPO_FECHA": ["tipofecha"], "FECHA_TEXTO_ORIGINAL": ["fechatextooriginal"],
    "TALLER": ["taller", "field10"], "FECHA_REGISTRO": ["fecharegistro"],
    "REFERENCIA": ["referencia"], "MOTIVO": ["motivo"], "SOLICITANTE": ["solicitante"], "DESTINO": ["destino"],
    "DURACION": ["duracion"], "PREPARACION": ["preparacion"], "CONFECCION": ["confeccion"], "TERMINACION": ["terminacion"],
    "CODIGOS": ["codigos"], "CBLS": ["cbls"], "DIMENSIONES": ["dimensiones"],
    "TAREAS_TALLER": ["tareasdeltaller", "tareastaller"], "TAREAS_FP_DM": ["tareasfpdm", "tareasfpdm"],
    "ES_ULTIMA_VERSION": ["esultimaversion"], "PASO_ANTERIOR_SP": ["pasoanterior"],
    # seguimiento ya rellenado en SharePoint
    "SEGUIDO": ["seguido"], "RESULTADO": ["resultado"], "COMENTARIOS": ["comentarios"],
    "SEGUIDO_POR": ["seguidoporantiguo", "seguidopor"],
    "SEGUIDO_POR_P": ["seguidoporp", "seguidoporpersona", "seguidopor"],
    "FECHA_SEGUIMIENTO": ["fechadeseguimiento", "fechaseguimiento"],
}


def _clave(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return "".join(c for c in t if c.isalnum())


def _valor(v):
    """Limpia lo que devuelve SharePoint: elecciones en JSON, decimales '26277.0', nulos."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    s = str(v).strip()
    if s in ("nan", "None", "NaT", "null"):
        return ""
    if s.startswith("{") or s.startswith("["):
        try:
            j = json.loads(s)
            if isinstance(j, dict):
                return str(j.get("Value") or j.get("value") or j.get("LookupValue") or j.get("Title")
                           or j.get("title") or j.get("DisplayName") or j.get("displayName") or j.get("Email") or "")
            if isinstance(j, list):
                return ", ".join(str(x.get("Value") or x.get("LookupValue") or x.get("Title") or x.get("title") or x)
                             if isinstance(x, dict) else str(x) for x in j)
        except Exception:
            pass
    if s.endswith(".0") and s[:-2].lstrip("-").isdigit():
        s = s[:-2]
    return s


def _fecha_local(v):
    """'2026-12-01T23:00:00Z' (UTC) -> '2026-12-02' (hora de España)."""
    s = _valor(v)
    if not s:
        return ""
    try:
        t = pd.Timestamp(s)
        if t.tzinfo is not None:
            t = t.tz_convert(ZONA)
        return t.strftime("%Y-%m-%d")
    except Exception:
        return s[:10]


def _leer_sharepoint():
    df = dataiku.Dataset(DATASET_AGENDA).get_dataframe(infer_with_pandas=False)
    cols = {_clave(c): c for c in df.columns}
    out = pd.DataFrame(index=df.index)
    for destino, candidatos in MAPA.items():
        col = next((cols[c] for c in candidatos if c in cols), None)
        out[destino] = df[col].map(_valor) if col is not None else ""
    for c in ("FECHA_PREVISTA", "FECHA_REGISTRO", "FECHA_SEGUIMIENTO"):
        col = next((cols[k] for k in MAPA[c] if k in cols), None)
        out[c] = df[col].map(_fecha_local) if col is not None else ""
    ult = out["ES_ULTIMA_VERSION"].str.lower()
    out = out[~ult.isin(["no", "false", "0"])]                     # solo la última versión de cada OQ
    out = out[out["AGENDA_ID"] != ""]
    out["SEGUIDO"] = out["SEGUIDO"].str.lower().map(lambda v: "Sí" if v in ("sí", "si", "true", "1", "yes") else "No")
    # "Seguido por (persona)" (columna Persona) manda; si está vacía, el texto antiguo
    out["SEGUIDO_POR"] = out["SEGUIDO_POR_P"].where(out["SEGUIDO_POR_P"] != "", out["SEGUIDO_POR"])
    out = out.drop(columns=["SEGUIDO_POR_P"])
    out["NOMBRE"] = ""
    return out.reset_index(drop=True)


def _refrescar():
    """Lee la lista en segundo plano; mientras tanto se sirven los datos anteriores."""
    if _cache.get("leyendo"):
        return
    _cache["leyendo"] = True
    try:
        t0 = time.time()
        _cache["agenda"] = _leer_sharepoint()
        _cache["t"], _cache["error"], _cache["seg_lectura"] = time.time(), "", round(time.time() - t0, 1)
    except Exception as e:
        _cache["error"] = f"{type(e).__name__}: {e}"
        logging.exception("Error leyendo %s", DATASET_AGENDA)
    finally:
        _cache["leyendo"] = False


def _agenda():
    if _cache["agenda"] is None or time.time() - _cache["t"] > REFRESCO_SEG:
        threading.Thread(target=_refrescar, daemon=True).start()
    if _cache["agenda"] is None:
        return None
    return _cache["agenda"].copy()


def _seguimiento():
    return _leer_csv(dataiku.Folder(CARPETA_SEGUIMIENTO), SEG_CSV, COLS_SEG)


def _oq_base(oq):
    """OQ26269-2 -> OQ26269 (el cierre vale para la OQ, sea cual sea la versión)."""
    import re
    m = re.match(r"\s*(OQ\s*\d+)", str(oq or ""), re.I)
    return m.group(1).upper().replace(" ", "") if m else str(oq or "").strip()


def _cierres():
    c = _leer_csv(dataiku.Folder(CARPETA_SEGUIMIENTO), CIERRE_CSV, COLS_CIERRE)
    return {r["OQ"]: r for r in c.to_dict("records") if r.get("OQ")}


def _hoy():
    return pd.Timestamp.now(tz=ZONA).strftime("%Y-%m-%d")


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
    hoy = _hoy()
    filas = []
    for r in agenda.to_dict("records"):
        if r["AGENDA_ID"] in seg.index:        # lo guardado desde la webapp manda sobre lo de SharePoint
            s = seg.loc[r["AGENDA_ID"]].to_dict()
            for c in ("SEGUIDO", "FECHA_SEGUIMIENTO", "SEGUIDO_POR", "RESULTADO", "COMENTARIOS",
                      "ACTUALIZADO_POR", "ACTUALIZADO_EN"):
                r[c] = s.get(c, "")
            r["ORIGEN"] = "Dataiku"
        else:
            r["ACTUALIZADO_POR"], r["ACTUALIZADO_EN"], r["ORIGEN"] = "", "", "SharePoint"
        r["SEGUIDO"] = r.get("SEGUIDO") or "No"
        r["RESULTADO"] = r.get("RESULTADO") if r.get("RESULTADO") in RESULTADOS else "Pendiente"
        r["ESTADO"] = _estado(r, hoy)
        r["OQ_BASE"] = _oq_base(r.get("OQ_ID"))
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
            f["PASO_ANTERIOR"] = f.get("PASO_ANTERIOR_SP", "")
    return filas


# ------------------------------------------------------------------ rutas
@app.route("/api/datos")
def api_datos():
    if _agenda() is None:   # primera lectura de SharePoint aún en curso (o con error)
        return _json({"cargando": not _cache["error"], "error": _cache["error"]}, 202 if not _cache["error"] else 500)
    login, nombre = _usuario()
    return _json({"hoy": _hoy(), "usuario": {"login": login, "nombre": nombre}, "resultados": RESULTADOS,
                  "resultados_finales": RESULTADOS_FINALES, "decisiones": DECISIONES, "cierres": _cierres(),
                  "filas": _datos(), "error": _cache["error"], "seg_lectura": _cache["seg_lectura"]})


@app.route("/api/seguimiento", methods=["POST"])
def api_guardar():
    d = request.get_json(force=True) or {}
    aid = str(d.get("AGENDA_ID", "")).strip()
    ag = _agenda()
    if not aid or ag is None or aid not in set(ag["AGENDA_ID"]):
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


@app.route("/api/cierre", methods=["POST"])
def api_cierre():
    """Resultado final de la OQ completa. RESULTADO_FINAL vacío = reabrir (se borra el cierre)."""
    d = request.get_json(force=True) or {}
    oq = _oq_base(d.get("OQ"))
    ag = _agenda()
    if not oq or ag is None or oq not in set(ag["OQ_ID"].map(_oq_base)):
        return _json({"error": "OQ no encontrada"}, 400)
    res = str(d.get("RESULTADO_FINAL") or "")
    if res and res not in RESULTADOS_FINALES:
        return _json({"error": "Resultado final no válido"}, 400)
    login, nombre = _usuario()
    fila = {
        "OQ": oq, "RESULTADO_FINAL": res,
        "DECISION": str(d.get("DECISION") or "")[:200] if res else "",
        "CONCLUSION": str(d.get("CONCLUSION") or "")[:4000] if res else "",
        "FECHA_CIERRE": (str(d.get("FECHA_CIERRE") or "")[:10] or _hoy()) if res else "",
        "CERRADO_POR": str(d.get("CERRADO_POR") or nombre)[:200] if res else "",
        "ACTUALIZADO_POR": login or nombre,
        "ACTUALIZADO_EN": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    carpeta = dataiku.Folder(CARPETA_SEGUIMIENTO)
    with _lock:
        c = _leer_csv(carpeta, CIERRE_CSV, COLS_CIERRE)
        c = c[c["OQ"] != oq]
        if res:
            c = pd.concat([c, pd.DataFrame([fila])], ignore_index=True)
        _escribir_csv(carpeta, CIERRE_CSV, c)
        h = _leer_csv(carpeta, CIERRE_HIST_CSV, COLS_CIERRE)
        _escribir_csv(carpeta, CIERRE_HIST_CSV, pd.concat([h, pd.DataFrame([fila])], ignore_index=True))
    return _json({"ok": True, "fila": fila})


@app.route("/api/recargar", methods=["POST"])
def api_recargar():
    _cache["t"] = 0
    _agenda()
    return _json({"ok": True})


# empezar a leer SharePoint nada más arrancar el backend
threading.Thread(target=_refrescar, daemon=True).start()


@app.route("/recurso/<path:nombre>")
def recurso(nombre):
    tipos = {".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf", ".otf": "font/otf",
             ".woff2": "font/woff2", ".woff": "font/woff", ".jpg": "image/jpeg",
             ".jpeg": "image/jpeg", ".webp": "image/webp"}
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
