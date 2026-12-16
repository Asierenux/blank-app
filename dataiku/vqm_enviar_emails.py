# -*- coding: utf-8 -*-
"""
Paso "Execute Python code" del escenario de Dataiku, después de la receta
vqm_ajuste_nominal. Manda un email por cada tambor cuya decisión no sea OK.

CONFIG: CANAL_EMAIL es el ID del canal de correo configurado por el administrador
de Dataiku (Administration > Settings > Notifications & Integrations).
"""
import pandas as pd

CANAL_EMAIL = "mail-smtp"                       # CONFIG
DESTINATARIOS = "responsable.vqm@empresa.com"   # CONFIG: separados por comas
ENLACE_EXCEL = "https://<tu-sharepoint>/..."     # CONFIG: enlace al Excel del SharePoint

ASUNTOS = {
    "APLICAR":   "[VQM] {tambor}: nominal ajustado {nominal_anterior:.3f} -> {nominal_nuevo:.3f} mm",
    "PENDIENTE": "[VQM] {tambor}: ajuste PENDIENTE DE VALIDAR (sugerido {nominal_sugerido:.3f} mm)",
    "BLOQUEADO": "[VQM] ALERTA {tambor}: desviación anómala, nominal NO modificado",
    "PAUSADO":   "[VQM] {tambor}: automático pausado, ajuste sugerido {nominal_sugerido:.3f} mm",
}

QUE_HACER = {
    "APLICAR": (
        "He movido el nominal automáticamente.\n"
        "- Si está bien: no hagas nada.\n"
        "- Si no está bien: vuelve a poner {nominal_anterior:.3f} en el Excel del SharePoint y\n"
        "  añade {tambor} a la variable de proyecto vqm_pausa para que no lo vuelva a mover."),
    "PENDIENTE": (
        "NO he tocado el nominal porque el ajuste se sale de lo permitido en automático.\n"
        "- Si das por bueno el ajuste: pon {{\"{tambor}\": {nominal_sugerido:.3f}}} (u otro valor)\n"
        "  en la variable de proyecto vqm_aprobaciones; se aplicará en la siguiente ejecución.\n"
        "- Si no: revisa el tambor y el puesto antes de cambiar nada."),
    "BLOQUEADO": (
        "NO he tocado el nominal: la desviación es demasiado grande para ser solo desgaste\n"
        "normal y puede haber un fallo real (tambor, enclavamientos, sensor).\n"
        "Revisa el tambor y el puesto. Si tras revisarlo hay que cambiar el nominal, usa\n"
        "vqm_aprobaciones. Si se ha reparado, actualiza también vqm_nominal_referencia."),
    "PAUSADO": (
        "El automático está pausado para este tambor (variable vqm_pausa).\n"
        "Quita {tambor} de vqm_pausa para reactivarlo."),
}


def cuerpo(r):
    datos = (
        "Tambor: {tambor}\n"
        "Decisión: {decision}\n"
        "Motivo: {motivo}\n\n"
        "Nominal anterior: {nominal_anterior:.3f} mm\n"
        "Nominal nuevo: {nominal_nuevo:.3f} mm\n"
        "Nominal sugerido: {nominal_sugerido:.3f} mm\n"
        "Desviación media (últimas {n_medidas}): {desviacion_media} mm\n"
        "Dispersión: {dispersion} mm\n"
        "Medidas fuera de tolerancia: {medidas_fuera_tolerancia}\n"
        "Offset acumulado desde reparación: {offset_acumulado:.3f} mm\n"
        "Diagnóstico: {diagnostico}\n"
        "Escrito en SharePoint: {escrito_en_sharepoint}\n"
    ).format(**r)
    return QUE_HACER[r["decision"]].format(**r) + "\n\n" + datos + "\nExcel: " + ENLACE_EXCEL


def main():
    import dataiku
    from dataiku.scenario import Scenario

    prop = dataiku.Dataset("vqm_propuesta_ajuste").get_dataframe()
    sender = Scenario().get_message_sender(CANAL_EMAIL)
    for r in prop.to_dict("records"):
        if r["decision"] not in ASUNTOS:
            continue
        if r["decision"] == "APLICAR" and not r["escrito_en_sharepoint"]:
            r["decision"] = "PENDIENTE"   # escritura desactivada: se avisa como propuesta
        sender.send(subject=ASUNTOS[r["decision"]].format(**r),
                    message=cuerpo(r),
                    recipient=DESTINATARIOS,
                    sendAsHTML=False)


if __name__ == "__main__":
    main()
