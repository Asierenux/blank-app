# -*- coding: utf-8 -*-
"""
Receta Python de Dataiku: ajuste del nominal de los tambores VQM.

Flujo:
  PI (AVEVA / OSIsoft)  ->  dataset "vqm_medidas"  (plugin PI System o receta previa)
  SharePoint Excel      ->  carpeta gestionada "sharepoint_vqm" (plugin SharePoint Online)
  Esta receta           ->  dataset "vqm_propuesta_ajuste"   (propuesta por tambor)
                            dataset "vqm_log_ajustes"         (historico; marcar "Append" en la receta)
                            y, solo si ESCRIBIR_EN_SHAREPOINT = True, actualiza el nominal en el Excel.

Dataset de entrada "vqm_medidas": una fila por medida de VQM con las columnas
  fecha (datetime), tambor (str, mismo ID que en el Excel), medida (float, mm)
Si en PI cada tambor tiene su propio tag, une los tags en una receta Prepare/Stack
antes de esta y anade la columna "tambor".

Todo lo marcado como CONFIG hay que revisarlo con la estructura real del Excel y de PI.
"""
import io
import math

import pandas as pd

# ----------------------------------------------------------------------------- CONFIG
N_MEDIDAS = 5            # medidas mas recientes de cada tambor que se promedian
BANDA_MUERTA = 0.10      # mm: por debajo no se ajusta
REDONDEO = 0.05          # mm: el ajuste se redondea a multiplos de esto
PASO_MAXIMO = 0.15       # mm: correccion maxima en una sola ejecucion
UMBRAL_ACUMULADO = 0.25  # mm: offset acumulado desde reparacion que dispara "REVISAR"

# Excel del SharePoint (CONFIG: ajustar a la estructura real)
EXCEL_RUTA = "/VQM/nominales_vqm.xlsx"   # ruta dentro de la carpeta gestionada
EXCEL_HOJA = "Nominales"
EXCEL_FILA_CABECERA = 1
COL_TAMBOR = "Tambor"          # nombre de la cabecera de cada columna
COL_NOMINAL = "Nominal"
COL_TOLERANCIA = "Tolerancia"

# Nominal de referencia de cada tambor (el que se puso tras la ultima reparacion /
# cambio de enclavamientos). Mejor guardarlo como variable de proyecto de Dataiku:
#   {"vqm_nominal_referencia": {"VQM-1": 0.50, "VQM-2": 0.30}}
NOMINAL_REFERENCIA_POR_DEFECTO = {}

# Seguridad: empezar SIEMPRE en False. Con False solo se generan propuestas.
ESCRIBIR_EN_SHAREPOINT = False
# ------------------------------------------------------------------------------------


def calcular_propuesta(medidas, nominales, tolerancia, referencia):
    """Logica pura (sin Dataiku) para poder probarla aparte.

    medidas     DataFrame con columnas fecha, tambor, medida
    nominales   dict tambor -> nominal vigente
    tolerancia  dict tambor -> tolerancia (+-mm)
    referencia  dict tambor -> nominal de referencia (si falta, se usa el vigente)
    """
    filas = []
    medidas = medidas.dropna(subset=["tambor", "medida"]).sort_values("fecha")
    for tambor, nominal in nominales.items():
        m = medidas[medidas["tambor"] == tambor].tail(N_MEDIDAS)
        tol = tolerancia.get(tambor)
        ref = referencia.get(tambor, nominal)
        n = len(m)
        desv = m["medida"] - nominal
        desv_media = float(desv.mean()) if n else float("nan")
        fuera = int((desv.abs() > tol).sum()) if (n and tol is not None) else 0

        ajuste = 0.0
        if n and abs(desv_media) >= BANDA_MUERTA:
            ajuste = math.copysign(
                min(round(abs(desv_media) / REDONDEO) * REDONDEO, PASO_MAXIMO),
                desv_media)
        propuesto = round(nominal + ajuste, 3)
        acumulado = round(propuesto - ref, 3)

        if n < N_MEDIDAS:
            estado = "POCOS DATOS"
            ajuste, propuesto, acumulado = 0.0, nominal, round(nominal - ref, 3)
        elif abs(acumulado) > UMBRAL_ACUMULADO:
            estado = "REVISAR TAMBOR / ENCLAVAMIENTOS"
        elif ajuste != 0:
            estado = "AJUSTAR NOMINAL"
        else:
            estado = "OK"

        filas.append({
            "tambor": tambor,
            "n_medidas": n,
            "ultima_medida": m["fecha"].max() if n else pd.NaT,
            "nominal_vigente": nominal,
            "tolerancia": tol,
            "desviacion_media": round(desv_media, 3) if n else None,
            "medidas_fuera_tolerancia": fuera,
            "ajuste_propuesto": round(ajuste, 3),
            "nominal_propuesto": propuesto,
            "nominal_referencia": ref,
            "offset_acumulado": acumulado,
            "estado": estado,
        })
    prop = pd.DataFrame(filas)

    # Diagnostico: si los dos tambores derivan igual -> puesto; si distinto -> tambor
    d = prop["desviacion_media"].dropna()
    if len(d) == 2:
        comun, dif = d.mean(), d.iloc[0] - d.iloc[1]
        if abs(comun) >= BANDA_MUERTA and abs(dif) < BANDA_MUERTA:
            diag = "Los dos derivan igual: apunta al PUESTO (enclavamientos)"
        elif abs(dif) >= BANDA_MUERTA:
            diag = "Derivan distinto: apunta al TAMBOR que mas se desvia"
        else:
            diag = "Sin deriva significativa"
    else:
        diag = "Faltan datos de algun tambor"
    prop["diagnostico"] = diag
    return prop


def leer_excel(contenido):
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(contenido))
    ws = wb[EXCEL_HOJA]
    cab = {str(c.value).strip(): c.column for c in ws[EXCEL_FILA_CABECERA] if c.value}
    nominales, tolerancias, filas = {}, {}, {}
    for r in range(EXCEL_FILA_CABECERA + 1, ws.max_row + 1):
        t = ws.cell(r, cab[COL_TAMBOR]).value
        if t is None:
            continue
        t = str(t).strip()
        nominales[t] = float(ws.cell(r, cab[COL_NOMINAL]).value)
        tolerancias[t] = float(ws.cell(r, cab[COL_TOLERANCIA]).value)
        filas[t] = r
    return wb, ws, cab, nominales, tolerancias, filas


def main():
    import dataiku

    medidas = dataiku.Dataset("vqm_medidas").get_dataframe()
    medidas["fecha"] = pd.to_datetime(medidas["fecha"])
    medidas["tambor"] = medidas["tambor"].astype(str).str.strip()

    carpeta = dataiku.Folder("sharepoint_vqm")
    with carpeta.get_download_stream(EXCEL_RUTA) as f:
        contenido = f.read()
    wb, ws, cab, nominales, tolerancias, filas = leer_excel(contenido)

    # Solo los tambores que aparecen en las medidas de VQM (los 2 VQM)
    tambores_vqm = set(medidas["tambor"].unique())
    nominales = {t: v for t, v in nominales.items() if t in tambores_vqm}

    variables = dataiku.get_custom_variables(typed=True)
    referencia = variables.get("vqm_nominal_referencia", NOMINAL_REFERENCIA_POR_DEFECTO)

    prop = calcular_propuesta(medidas, nominales, tolerancias, referencia)
    prop["fecha_calculo"] = pd.Timestamp.now()
    prop["escrito_en_sharepoint"] = False

    if ESCRIBIR_EN_SHAREPOINT:
        cambios = prop[prop["estado"] == "AJUSTAR NOMINAL"]
        if len(cambios):
            for _, row in cambios.iterrows():
                ws.cell(filas[row["tambor"]], cab[COL_NOMINAL]).value = float(row["nominal_propuesto"])
            buf = io.BytesIO()
            wb.save(buf)
            carpeta.upload_stream(EXCEL_RUTA, io.BytesIO(buf.getvalue()))
            prop.loc[cambios.index, "escrito_en_sharepoint"] = True

    dataiku.Dataset("vqm_propuesta_ajuste").write_with_schema(prop)
    dataiku.Dataset("vqm_log_ajustes").write_with_schema(prop)  # receta en modo Append


if __name__ == "__main__":
    main()
