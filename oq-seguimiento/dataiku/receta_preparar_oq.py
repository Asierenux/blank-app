# -*- coding: utf-8 -*-
"""
Receta Python de Dataiku: preparar_oq
  Entrada : carpeta gestionada  "oq_excel"   (dentro, el archivo OQ_BBDD.xlsm; si hay varios, coge el más reciente)
  Salida  : dataset             "oq_agenda"  (una fila por ejecución: OQ + fecha + taller, solo última versión)

Variable de proyecto opcional:  "oq_desde"  (p. ej. "2026-01-01")  -> solo OQ registradas desde esa fecha.
No modifica el Excel: solo lo lee.
"""
import io
import re
from datetime import date, datetime

import dataiku
import pandas as pd

CARPETA_EXCEL = "oq_excel"
DATASET_SALIDA = "oq_agenda"

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7,
         "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}
# Columna de tareas del taller según "DÓNDE"
TALLER_COL = {"OCT1": "TALLER_OCT1", "OCT2": "TALLER_OCT2_EXT", "EXT": "TALLER_OCT2_EXT",
              "OCT3": "TALLER_OCT3_FMU"}


def _year(y, ref):
    if y is None:
        return ref.year
    y = int(y)
    return y + 2000 if y < 100 else y


def parse_fecha(valor, ref):
    """(fecha, tipo) con tipo EXACTA | APROXIMADA | SIN_FECHA. Mismas reglas que el flujo de SharePoint."""
    if isinstance(valor, (datetime, pd.Timestamp)):
        return valor.date(), "EXACTA"
    if isinstance(valor, date):
        return valor, "EXACTA"
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None, "SIN_FECHA"
    t = re.sub(r"\s*([/-])\s*", r"\1", str(valor).strip().lower())
    if not t:
        return None, "SIN_FECHA"
    aprox = bool(re.search(r"partir|desde|próxim|proxim|aprox|semana|\bs\.?\s*\d|antes", t))

    def ok(y, m, d, forzar_aprox=False):
        try:
            return date(y, m, d), "APROXIMADA" if (aprox or forzar_aprox) else "EXACTA"
        except ValueError:
            return None

    m = re.search(r"(?<!\d)(\d{1,2})(?:[-,y]\d{1,2})+/(\d{1,2})/(\d{4}|\d{2})(?!\d)", t)
    if m:
        r = ok(_year(m.group(3), ref), int(m.group(2)), int(m.group(1)), True)
        if r:
            return r
    m = re.search(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d{2})(?!\d)", t)
    if m:
        r = ok(_year(m.group(3), ref), int(m.group(2)), int(m.group(1)))
        if r:
            return r
    m = re.search(r"(?<!\d)(\d{1,2})(?:[/-]\d{1,2})?\s*(?:de\s+)?(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)", t)
    if m:
        r = ok(ref.year, MESES[m.group(2)], int(m.group(1)))
        if r:
            return r
    m = re.search(r"(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)[a-zé]*\s*(?:de\s*)?(\d{4})?", t)
    if m and re.search(r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)", t):
        r = ok(_year(m.group(2), ref), MESES[m.group(1)], 1, True)
        if r:
            return r
    m = re.search(r"(?<!\d)(\d{1,2})[/-](\d{1,2})(?![\d/-])", t)
    if m:
        r = ok(ref.year, int(m.group(2)), int(m.group(1)))
        if r:
            return r
    m = re.search(r"\bs(?:emana)?\.?\s*(\d{1,2})\b", t)
    if m:
        try:
            return date.fromisocalendar(ref.year, int(m.group(1)), 1), "APROXIMADA"
        except ValueError:
            pass
    if re.search(r"inmediat|cuanto antes|antes posible|^ya$|urgente", t):
        return ref.date(), "APROXIMADA"
    return None, "SIN_FECHA"


def limpia(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    s = str(v).strip()
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return "" if s.upper() == "RAS" or s == "-" else s


def une(r, prefijo, sep=", ", mayus=False):
    vals = [limpia(r.get(f"{prefijo}_{i}")) for i in range(1, 6)]
    vals = [v.upper() if mayus else v for v in vals if v]
    return sep.join(vals)


def construir_agenda(df, desde=None):
    df = df[df["OQ_NUMERO"].notna()].copy()
    df["OQ_NUMERO"] = df["OQ_NUMERO"].astype(int)
    df["OQ_VERSION"] = df["OQ_VERSION"].fillna(1).astype(int)
    df = df[df["OQ_VERSION"] == df.groupby("OQ_NUMERO")["OQ_VERSION"].transform("max")]  # última versión
    df["OQ_FECHA"] = pd.to_datetime(df["OQ_FECHA"], errors="coerce")
    if desde:
        df = df[df["OQ_FECHA"] >= pd.Timestamp(desde)]
    filas = []
    for _, r in df.iterrows():
        oq_id = f"OQ{r['OQ_NUMERO']}-{r['OQ_VERSION']}"
        ref = r["OQ_FECHA"].to_pydatetime() if pd.notna(r["OQ_FECHA"]) else datetime.now()
        for n in (1, 2, 3):
            fv, donde = r[f"EJECUCION_FECHA_{n}"], limpia(r[f"EJECUCION_DONDE_{n}"]).upper()
            if not limpia(fv) and not donde:
                continue
            f, tipo = parse_fecha(fv, ref)
            col = next((c for k, c in TALLER_COL.items() if k in donde), None)
            filas.append({
                "AGENDA_ID": f"{oq_id}#{n}",
                "OQ_ID": oq_id,
                "OQ_NUMERO": int(r["OQ_NUMERO"]),
                "OQ_VERSION": int(r["OQ_VERSION"]),
                "N_EJECUCION": n,
                "FECHA_PREVISTA": f.isoformat() if f else "",
                "TIPO_FECHA": tipo,
                "FECHA_TEXTO_ORIGINAL": "" if isinstance(fv, (datetime, pd.Timestamp, date)) else limpia(fv),
                "TALLER": donde,
                "FECHA_REGISTRO": ref.date().isoformat(),
                "NOMBRE": limpia(r["OQ_NOMBRE"]),
                "MOTIVO": limpia(r["OQ_MOTIVO"]),
                "REFERENCIA": limpia(r["OQ_REFERENCIA"]),
                "SOLICITANTE": limpia(r["OQ_SOLICITANTE"]),
                "DESTINO": limpia(r["OQ_DESTINO"]),
                "DURACION": limpia(r["OQ_DURACION"]),
                "PREPARACION": limpia(r["OQ_PREPARACION"]),
                "CONFECCION": limpia(r["OQ_CONFECCION"]),
                "TERMINACION": limpia(r["OQ_TERMINACION"]),
                "CODIGOS": une(r, "CODIGO"),
                "CBLS": une(r, "CBL", mayus=True),
                "DIMENSIONES": une(r, "DIMENSION", sep=" | "),
                "TAREAS_TALLER": limpia(r[col]) if col else "",
                "TAREAS_FP_DM": limpia(r["TALLER_FP_FM"]),
            })
    return pd.DataFrame(filas)


def leer_excel_de_carpeta(nombre_carpeta):
    carpeta = dataiku.Folder(nombre_carpeta)
    rutas = [p for p in carpeta.list_paths_in_partition() if p.lower().endswith((".xlsm", ".xlsx"))]
    if not rutas:
        raise Exception("No hay ningún .xlsm/.xlsx en la carpeta " + nombre_carpeta)
    rutas.sort(key=lambda p: carpeta.get_path_details(p).get("lastModified", 0), reverse=True)
    with carpeta.get_download_stream(rutas[0]) as s:
        datos = s.read()
    return pd.read_excel(io.BytesIO(datos), sheet_name="OQ", dtype=object)


if __name__ == "__main__":
    desde = dataiku.get_custom_variables().get("oq_desde", "2026-01-01")
    agenda = construir_agenda(leer_excel_de_carpeta(CARPETA_EXCEL), desde)
    dataiku.Dataset(DATASET_SALIDA).write_with_schema(agenda)
