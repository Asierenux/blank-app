# -*- coding: utf-8 -*-
"""
Receta Python de Dataiku: ajuste del nominal de los tambores VQM con validación.

Flujo:
  PI (AVEVA / OSIsoft)  ->  dataset "vqm_medidas"  (plugin PI System o receta previa)
  SharePoint Excel      ->  carpeta gestionada "sharepoint_vqm" (plugin SharePoint Online)
  Esta receta           ->  dataset "vqm_propuesta_ajuste"  (decisión de esta ejecución)
                            dataset "vqm_log_ajustes"        (histórico; receta en modo Append)
                            y actualiza el nominal en el Excel SOLO cuando la decisión es APLICAR.
  Paso de escenario     ->  vqm_enviar_emails.py manda un email por cada tambor que no esté OK.

Decisiones posibles para cada tambor:
  OK         desviación dentro de la banda muerta: no se toca nada, no hay email.
  APLICAR    ajuste pequeño y medidas estables: se cambia el nominal y se manda email
             INFORMATIVO ("lo he movido de A a B; si está bien no hagas nada").
  PENDIENTE  ajuste mayor de lo permitido en automático o medidas inestables:
             NO se cambia; email pidiendo validación. Se aprueba con la variable de
             proyecto "vqm_aprobaciones" (ver abajo).
  BLOQUEADO  desviación enorme, medidas fuera de tolerancia u offset acumulado excesivo:
             posible fallo REAL. NO se cambia; email de ALERTA.
  PAUSADO    alguien ha pausado el automático para ese tambor (variable "vqm_pausa").

Variables de proyecto de Dataiku (Proyecto > Variables), en JSON:
  "vqm_nominal_referencia": {"VQM-1": 0.50, "VQM-2": 0.30}
        nominal puesto tras la última reparación / cambio de enclavamientos.
  "vqm_aprobaciones": {"VQM-1": 0.65}
        valor validado por una persona; en la siguiente ejecución se escribe tal cual
        y se borra la aprobación.
  "vqm_pausa": {"VQM-1": true}
        desactiva los cambios automáticos de ese tambor (por ejemplo después de
        deshacer a mano un ajuste que no era bueno). Se siguen calculando y avisando.

Todo lo marcado como CONFIG hay que revisarlo con la estructura real del Excel y de PI.
"""
import io
import math

import pandas as pd

# ----------------------------------------------------------------------------- CONFIG
N_MEDIDAS = 5             # medidas más recientes de cada tambor que se promedian
BANDA_MUERTA = 0.10       # mm: por debajo no se ajusta
REDONDEO = 0.05           # mm: el ajuste se redondea a múltiplos de esto
PASO_MAXIMO = 0.15        # mm: corrección máxima automática en una ejecución

# Límites de validación
LIMITE_AUTO = 0.20        # mm: |desviación media| por encima -> PENDIENTE (no automático)
DISPERSION_MAX = 0.10     # mm: desviación típica de las últimas N por encima -> PENDIENTE
LIMITE_BLOQUEO = 0.40     # mm: |desviación media| por encima -> BLOQUEADO (posible fallo real)
UMBRAL_ACUMULADO = 0.25   # mm: offset acumulado desde reparación por encima -> BLOQUEADO

# Excel del SharePoint (CONFIG: ajustar a la estructura real)
EXCEL_RUTA = "/VQM/nominales_vqm.xlsx"   # ruta dentro de la carpeta gestionada
EXCEL_HOJA = "Nominales"
EXCEL_FILA_CABECERA = 1
COL_TAMBOR = "Tambor"
COL_NOMINAL = "Nominal"
COL_TOLERANCIA = "Tolerancia"

# Interruptor general. Con False nunca se escribe en el SharePoint: solo propuestas
# y emails. Pasar a True cuando se haya validado unas semanas.
ESCRIBIR_EN_SHAREPOINT = False
# ------------------------------------------------------------------------------------


def _redondear_ajuste(desv):
    return math.copysign(min(round(abs(desv) / REDONDEO) * REDONDEO, PASO_MAXIMO), desv)


def calcular_propuesta(medidas, nominales, tolerancia, referencia,
                       aprobaciones=None, pausa=None):
    """Lógica pura (sin Dataiku) para poder probarla aparte.

    medidas       DataFrame con columnas fecha, tambor, medida
    nominales     dict tambor -> nominal vigente
    tolerancia    dict tambor -> tolerancia (±mm)
    referencia    dict tambor -> nominal de referencia (si falta, se usa el vigente)
    aprobaciones  dict tambor -> nominal aprobado por una persona
    pausa         dict tambor -> True si el automático está pausado
    """
    aprobaciones = aprobaciones or {}
    pausa = pausa or {}
    filas = []
    medidas = medidas.dropna(subset=["tambor", "medida"]).sort_values("fecha")
    for tambor, nominal in nominales.items():
        m = medidas[medidas["tambor"] == tambor].tail(N_MEDIDAS)
        tol = tolerancia.get(tambor)
        ref = referencia.get(tambor, nominal)
        n = len(m)
        desv = m["medida"] - nominal
        desv_media = float(desv.mean()) if n else float("nan")
        dispersion = float(desv.std()) if n > 1 else float("nan")
        fuera = int((desv.abs() > tol).sum()) if (n and tol is not None) else 0
        ajuste_calc = _redondear_ajuste(desv_media) if n else 0.0
        acum_si_aplica = round(nominal + ajuste_calc - ref, 3)

        motivos = []
        if tambor in aprobaciones:
            decision = "APLICAR"
            nuevo = float(aprobaciones[tambor])
            motivos.append("Aprobado manualmente: %.3f" % nuevo)
        elif n < N_MEDIDAS:
            decision, nuevo = "OK", nominal
            motivos.append("Pocos datos (%d de %d medidas)" % (n, N_MEDIDAS))
        else:
            if abs(desv_media) > LIMITE_BLOQUEO:
                motivos.append("Desviación media %.3f mm > límite de bloqueo %.2f mm"
                               % (desv_media, LIMITE_BLOQUEO))
            if fuera:
                motivos.append("%d de las últimas %d medidas fuera de tolerancia" % (fuera, n))
            if abs(desv_media) >= BANDA_MUERTA and abs(acum_si_aplica) > UMBRAL_ACUMULADO:
                motivos.append("Offset acumulado %.3f mm > %.2f mm desde la última reparación"
                               % (acum_si_aplica, UMBRAL_ACUMULADO))
            if motivos:
                decision, nuevo = "BLOQUEADO", nominal
            elif abs(desv_media) < BANDA_MUERTA:
                decision, nuevo = "OK", nominal
            else:
                if abs(desv_media) > LIMITE_AUTO:
                    motivos.append("Desviación media %.3f mm > límite automático %.2f mm"
                                   % (desv_media, LIMITE_AUTO))
                if dispersion > DISPERSION_MAX:
                    motivos.append("Medidas inestables (dispersión %.3f mm > %.2f mm)"
                                   % (dispersion, DISPERSION_MAX))
                if motivos:
                    decision, nuevo = "PENDIENTE", nominal
                elif pausa.get(tambor):
                    decision, nuevo = "PAUSADO", nominal
                    motivos.append("Automático pausado; ajuste sugerido %+.3f mm" % ajuste_calc)
                else:
                    decision, nuevo = "APLICAR", round(nominal + ajuste_calc, 3)
                    motivos.append("Ajuste automático %+.3f mm" % ajuste_calc)

        # Sugerido = corrección completa (sin el límite de paso), para quien valide
        sugerido = round(nominal + round(desv_media / REDONDEO) * REDONDEO, 3) if n else nominal
        filas.append({
            "tambor": tambor,
            "decision": decision,
            "motivo": "; ".join(motivos),
            "n_medidas": n,
            "ultima_medida": m["fecha"].max() if n else pd.NaT,
            "tolerancia": tol,
            "desviacion_media": round(desv_media, 3) if n else None,
            "dispersion": round(dispersion, 3) if n > 1 else None,
            "medidas_fuera_tolerancia": fuera,
            "nominal_anterior": nominal,
            "nominal_nuevo": round(nuevo, 3),
            "nominal_sugerido": sugerido,
            "nominal_referencia": ref,
            "offset_acumulado": round(nuevo - ref, 3),
        })
    prop = pd.DataFrame(filas)

    # Diagnóstico: si los dos tambores derivan igual -> puesto; si distinto -> tambor
    d = prop["desviacion_media"].dropna()
    if len(d) == 2:
        comun, dif = d.mean(), d.iloc[0] - d.iloc[1]
        if abs(comun) >= BANDA_MUERTA and abs(dif) < BANDA_MUERTA:
            diag = "Los dos derivan igual: apunta al PUESTO (enclavamientos)"
        elif abs(dif) >= BANDA_MUERTA:
            diag = "Derivan distinto: apunta al TAMBOR que más se desvía"
        else:
            diag = "Sin deriva significativa"
    else:
        diag = "Faltan datos de algún tambor"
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

    tambores_vqm = set(medidas["tambor"].unique())
    nominales = {t: v for t, v in nominales.items() if t in tambores_vqm}

    variables = dataiku.get_custom_variables(typed=True)
    referencia = variables.get("vqm_nominal_referencia", {})
    aprobaciones = variables.get("vqm_aprobaciones", {})
    pausa = variables.get("vqm_pausa", {})

    prop = calcular_propuesta(medidas, nominales, tolerancias, referencia, aprobaciones, pausa)
    prop["fecha_calculo"] = pd.Timestamp.now()
    prop["escrito_en_sharepoint"] = False

    aplicar = prop[(prop["decision"] == "APLICAR")
                   & (prop["nominal_nuevo"] != prop["nominal_anterior"])]
    if ESCRIBIR_EN_SHAREPOINT and len(aplicar):
        for _, row in aplicar.iterrows():
            ws.cell(filas[row["tambor"]], cab[COL_NOMINAL]).value = float(row["nominal_nuevo"])
        buf = io.BytesIO()
        wb.save(buf)
        carpeta.upload_stream(EXCEL_RUTA, io.BytesIO(buf.getvalue()))
        prop.loc[aplicar.index, "escrito_en_sharepoint"] = True

        # Las aprobaciones manuales se consumen: se borran una vez escritas
        usadas = [t for t in aplicar["tambor"] if t in aprobaciones]
        if usadas:
            proyecto = dataiku.api_client().get_default_project()
            v = proyecto.get_variables()
            for t in usadas:
                v["standard"].get("vqm_aprobaciones", {}).pop(t, None)
            proyecto.set_variables(v)

    dataiku.Dataset("vqm_propuesta_ajuste").write_with_schema(prop)
    dataiku.Dataset("vqm_log_ajustes").write_with_schema(prop)  # receta en modo Append


if __name__ == "__main__":
    main()
