"""Genera el plan de entrega (Markdown con un bloque JSON) que lee la skill activar-automatizaciones-gwl.

Uso:
  python3 build_plan.py rfm_<slug>.json copy_<slug>.json plan_rfm_<slug>.md [url_laminas]
"""
import json, sys

A = json.load(open(sys.argv[1]))
C = json.load(open(sys.argv[2]))
OUT = sys.argv[3]
URL = sys.argv[4] if len(sys.argv) > 4 else ""
cells = {c["key"]: c for row in A["cuadricula"] for c in row}
R = A["rangos"]
seg = C.get("segmentos", {})

autom = []
for key, msg in seg.items():
    if not msg:
        continue
    if key == "inactivo":
        autom.append(dict(grupo="Inactivos", celda="inactivo", rfmSegmentName="RfmInactive", clientes_hoy=A["inactivos"], push=msg, sellos_regalo=0))
    else:
        c = cells[key]
        autom.append(dict(grupo=c["nombre"], celda=key, rfmSegmentName=c["boomerang"], clientes_hoy=c["clientes"], push=msg, sellos_regalo=0))

T = A.get("tarjeta", {})
ex = C.get("extras", {})
if ex.get("resena"):
    c = cells["r0f1"]
    autom.append(dict(grupo="Reseña (repetidores activos)", celda="r0f1", rfmSegmentName=c["boomerang"], clientes_hoy=c["clientes"], push=ex["resena"],
                      sellos_regalo=0, retraso_min=120, requiere="resena", listo=bool(T.get("resena", {}).get("activo"))))
if ex.get("referidos"):
    c = cells["r0f2"]
    autom.append(dict(grupo="Referidos (fans activos)", celda="r0f2", rfmSegmentName=c["boomerang"], clientes_hoy=c["clientes"], push=ex["referidos"],
                      sellos_regalo=0, retraso_min=60, requiere="referidos", listo=bool(T.get("referidos", {}).get("activo"))))
unidad = "stamp" if T.get("tipo", "stamp") == "stamp" else "point"
dec = {x["id"]: dict(pregunta=x["pregunta"], respuesta="pendiente", **{k: v for k, v in x.items() if k not in ("id", "pregunta")})
       for x in C.get("decisiones", []) if x.get("id")}
env = C.get("envios", {})
unicos = []
if env.get("sin_estrenar") and A["sin_estrenar"]:
    unicos.append(dict(nombre="Tarjetas sin estrenar", audiencia="tarjetas", tarjetas=A["sin_estrenar_tarjetas"], push=env["sin_estrenar"]))
if env.get("enfriandose"):
    ks = [k for k in ("r1f0", "r1f1", "r1f2", "r2f0", "r2f1", "r2f2") if cells[k]["clientes"]]
    unicos.append(dict(nombre="Clientes que se están enfriando", audiencia="segmentos", celdas=ks,
                       rfmSegmentNames=[cells[k]["boomerang"] for k in ks], clientes_hoy=sum(cells[k]["clientes"] for k in ks), push=env["enfriandose"]))

for k, x in dec.items():
    if k == "regalo":
        x.setdefault("accrualUnit", unidad)
plan = dict(version=2, modo=A.get("modo", "completo"), tipo_tarjeta=T.get("tipo"), sugerencias_config=A.get("sugerencias_config", []), negocio=A["negocio"], company_id=A["company_id"], template_id=A["template_id"], fecha_analisis=A["fecha_corte"],
            laminas=URL, rangos=R, conteo_esperado={k: c["clientes"] for k, c in cells.items()} | {"inactivo": A["inactivos"]},
            mapeo_segmentos="inferido: verificar por conteos con list_segments antes de crear nada",
            cuando=C.get("cuando", ""), envios_unicos=unicos, automatizaciones=autom, decisiones=dec)

L = [f"# Plan RFM · {A['negocio']}", "",
     f"Análisis del {A['fecha_corte']} · company_id {A['company_id']} · tarjeta {A['template_id']}" + (f" · láminas: {URL}" if URL else ""), "",
     "## Estado", "- [ ] El dueño aprobó la propuesta", "- [ ] Rangos aplicados a mano en Boomerang (Ajustes → RFM)", "- [ ] Decisiones contestadas (abajo)", "",
     *(["> Modo ligero: los conteos son de la configuración RFM actual de la cuenta; al aplicar los rangos nuevos van a cambiar.", ""] if A.get("modo") == "ligero" else []),
     "## Rangos a aplicar en Ajustes → RFM",
     f"- Recencia: {R['recencia'][0][0]}–{R['recencia'][0][1]} / {R['recencia'][1][0]}–{R['recencia'][1][1]} / {R['recencia'][2][0]}–{R['recencia'][2][1]} días",
     f"- Frecuencia: 1 / 2–{R['frecuencia'][1][1]} / {R['frecuencia'][2][0]}+ visitas", "",
     "## Decisiones del dueño (cambia 'pendiente' por 'si' o 'no' en el JSON)"]
L += [f"- {d['pregunta']}" for d in dec.values()] or ["- Ninguna"]
L += ["", "## Ajustes sugeridos a la tarjeta (para platicar con el dueño)"] + ([f"- {x['texto']}" for x in A.get("sugerencias_config", [])] or ["- Ninguno"])
L += ["", "## Envíos únicos"] + [f"- {u['nombre']} ({len(u.get('tarjetas', [])) or u.get('clientes_hoy')}): {u['push']}" for u in unicos]
L += ["", "## Automatizaciones (una por grupo)"] + [f"- {a['grupo']} ({a['clientes_hoy']} hoy){'' if a.get('listo', True) else ' · requiere activar ' + {'resena': 'reseñas', 'referidos': 'referidos'}[a['requiere']]}: {a['push']}" for a in autom]
L += ["", "## Datos para la skill activar-automatizaciones-gwl", "```json", json.dumps(plan, ensure_ascii=False, indent=1), "```", ""]
open(OUT, "w").write("\n".join(L))
print("ok", OUT, f"{len(autom)} automatizaciones, {len(unicos)} envios unicos")
