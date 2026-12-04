# -*- coding: utf-8 -*-
"""
DIAGNÓSTICO: ¿puede Dataiku escribir en la lista OQ_Agenda fila a fila (sin tocar el resto de la lista)?

Ejecútalo en un NOTEBOOK de Python del proyecto (Notebooks -> + New notebook -> Python), celda a celda o entero.
No imprime ningún token ni contraseña. Por defecto SOLO LEE. La prueba de escritura está desactivada
(PROBAR_ESCRITURA = False); si la activas, reescribe en UNA fila el mismo valor que ya tiene en "Comentarios"
(no cambia el dato, solo la fecha de "Modificado").

Rellena las 3 variables de abajo y pega aquí el resultado completo.
"""
import base64
import json

import dataiku
import requests

CONEXION = "VIT-SHAREPOINT-GLOBAL"                       # nombre de la conexión de SharePoint en Dataiku
SITIO = "https://TU-EMPRESA.sharepoint.com/sites/TU-SITIO"   # URL del sitio "Ordenes de Calidad" (cópiala del navegador)
LISTA = "OQ_Agenda"
PROBAR_ESCRITURA = False                                  # True solo cuando lo hayamos hablado

client = dataiku.api_client()
print("1) Usuario que ejecuta:", client.get_auth_info().get("authIdentifier"))

# ---------- 2) ¿Qué tipo de conexión es y podemos leer su credencial?
info, token = None, None
try:
    info = client.get_connection(CONEXION).get_info(contextual_project_key=dataiku.default_project_key())
    print("2) Tipo de conexión:", info.get_type(), "| modo de credenciales:", info.get("credentialsMode"))
    print("   Parámetros (solo nombres):", sorted((info.get_params() or {}).keys()))
except Exception as e:
    print("2) NO se pueden leer los detalles de la conexión:", type(e).__name__, str(e)[:300])
    print("   -> Un admin de Dataiku debe permitir 'Details readable by' para tu grupo en esa conexión.")

if info is not None:
    for metodo in ("get_oauth2_credential", "get_basic_credential"):
        try:
            cred = getattr(info, metodo)()
            print("   %s: disponible (claves: %s)" % (metodo, sorted(cred.keys())))
            if metodo == "get_oauth2_credential":
                token = cred.get("accessToken")
        except Exception as e:
            print("   %s: no disponible (%s)" % (metodo, str(e)[:120]))


# ---------- 3) ¿Para qué sirve el token? (se decodifica la cabecera pública, sin mostrarlo)
def claims(tok):
    try:
        p = tok.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
    except Exception:
        return {}


aud = ""
if token:
    c = claims(token)
    aud = str(c.get("aud", ""))
    print("3) Token OAuth -> audiencia:", aud)
    print("   Permisos delegados (scp):", c.get("scp", "-"))
    print("   Permisos de aplicación (roles):", c.get("roles", "-"))
    print("   ¿Token de usuario o de aplicación?:", "usuario" if c.get("upn") or c.get("scp") else "aplicación")
else:
    print("3) Sin token OAuth: no se puede probar la API desde Python con esta conexión.")

# ---------- 4) Lectura y (opcional) escritura de UNA fila
H = {"Authorization": "Bearer %s" % token, "Accept": "application/json"} if token else {}
if token and ("graph.microsoft.com" in aud or aud == "00000003-0000-0000-c000-000000000000"):
    host, ruta = SITIO.replace("https://", "").split("/", 1)
    r = requests.get("https://graph.microsoft.com/v1.0/sites/%s:/%s" % (host, ruta), headers=H, timeout=30)
    print("4) Graph · sitio:", r.status_code, r.json().get("displayName") if r.ok else r.text[:300])
    if r.ok:
        sid = r.json()["id"]
        r = requests.get("https://graph.microsoft.com/v1.0/sites/%s/lists/%s/items?$top=1&$expand=fields" % (sid, LISTA), headers=H, timeout=30)
        print("   Graph · leer 1 fila de %s:" % LISTA, r.status_code, "" if r.ok else r.text[:300])
        if r.ok and r.json().get("value"):
            it = r.json()["value"][0]
            campos = it["fields"]
            col = next((k for k in campos if k in ("Comentarios", "field_27")), None)
            print("   Fila de prueba: id", it["id"], "| columna comentarios interna:", col)
            if PROBAR_ESCRITURA and col:
                w = requests.patch("https://graph.microsoft.com/v1.0/sites/%s/lists/%s/items/%s/fields" % (sid, LISTA, it["id"]),
                                   headers=dict(H, **{"Content-Type": "application/json"}),
                                   json={col: campos.get(col) or ""}, timeout=30)
                print("   Graph · ESCRITURA (mismo valor):", w.status_code, "OK, se puede escribir" if w.ok else w.text[:300])
elif token and "sharepoint.com" in aud:
    r = requests.get(SITIO + "/_api/web/lists/GetByTitle('%s')/items?$top=1" % LISTA,
                     headers=dict(H, Accept="application/json;odata=nometadata"), timeout=30)
    print("4) SharePoint REST · leer 1 fila:", r.status_code, "" if r.ok else r.text[:300])
    if r.ok and r.json().get("value"):
        it = r.json()["value"][0]
        col = next((k for k in it if k in ("field_27", "Comentarios")), None)
        print("   Fila de prueba: Id", it.get("Id"), "| columna comentarios interna:", col)
        if PROBAR_ESCRITURA and col:
            w = requests.post(SITIO + "/_api/web/lists/GetByTitle('%s')/items(%s)/ValidateUpdateListItem" % (LISTA, it["Id"]),
                              headers=dict(H, **{"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}),
                              json={"formValues": [{"FieldName": col, "FieldValue": it.get(col) or ""}], "bNewDocumentUpdate": False}, timeout=30)
            ok = w.ok and not any(v.get("HasException") for v in w.json().get("value", []))
            print("   SharePoint REST · ESCRITURA (mismo valor):", w.status_code, "OK, se puede escribir" if ok else w.text[:300])
print("\nFin. Copia todo lo de arriba y pégalo en el chat.")
