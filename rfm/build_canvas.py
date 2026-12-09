"""Arma las 3 laminas (1080x1350) del lienzo de diseno con el estilo de los reportes GW Loyalty.

Uso:
  python3 build_canvas.py rfm_<slug>.json copy_<slug>.json <carpeta_salida> <url_logo_blanco> <url_logo_tinta>

Escribe <carpeta_salida>/project/{canvas.json,Main.dc.html,Segmentos.dc.html,Aprobacion.dc.html}.
Las urls de logo son las /_blob/<id> que devuelve upload_asset para ese lienzo.
"""
import json, os, re, sys
from datetime import datetime, timezone
from html import escape as e

A = json.load(open(sys.argv[1]))
C = json.load(open(sys.argv[2]))
OUT = os.path.join(sys.argv[3], "project")
LOGO_W, LOGO_T = sys.argv[4], sys.argv[5]
os.makedirs(OUT, exist_ok=True)

INK, MINT, DEEP, FOREST, GREY, CREAM = "#121D1F", "#6CCAA8", "#243F3A", "#3C6E5F", "#616161", "#F7F9F4"
MUTED = "rgba(255,255,255,0.65)"
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]+")


def clean(s):
    return re.sub(r"\s{2,}", " ", EMOJI.sub("", s)).strip()


HEAD = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
body{{margin:0}}
</style>
</helmet>
"""
TAIL = """</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":1080,"height":1350}}'>
class Component extends DCLogic {
renderVals() { return {}; }
}
</script>
</body>
</html>
"""
ROOT = '<div style="width: 1080px; height: 1350px; box-sizing: border-box; padding: 80px 60px 0; background: {bg}; font-family: Poppins, sans-serif; color: {fg}; position: relative; display: flex; flex-direction: column">'
LABEL = 'font-size: 20px; font-weight: 500; letter-spacing: 0.06em'


def progress(n, dark):
    on = MINT if dark else INK
    off = "rgba(255,255,255,0.2)" if dark else "rgba(18,29,31,0.15)"
    bars = "".join(f'<div style="width: 64px; height: 6px; border-radius: 3px; background: {on if i <= n else off}"></div>' for i in (1, 2, 3))
    return (f'<div style="position: absolute; left: 60px; right: 60px; bottom: 90px; display: flex; align-items: center; justify-content: space-between">'
            f'<div style="display: flex; gap: 10px">{bars}</div>'
            f'<span style="font-size: 22px; font-weight: 500; letter-spacing: 0.06em; color: {on}">DESLIZA →</span></div>')


def rango(r):
    return f"{r[0]}–{r[1]} días"


R = A["rangos"]
rec, fr = R["recencia"], R["frecuencia"]
fr_lbl = ["1 visita", f"2–{fr[1][1]} visitas" if fr[1][1] > 2 else "2 visitas", f"{fr[2][0]}+ visitas"]
cells = {c["key"]: c for row in A["cuadricula"] for c in row}
ret = A["retencion"]
pct = ret.get("cohorte_14d_pct")

# ---------------- Lamina 1 ----------------
stats = []
if pct is not None and ret["cohorte_14d"] >= 10:
    stats.append((f"{round(pct / 10)} de 10", "clientes vuelven en menos de 2 semanas"))
else:
    stats.append((str(A["clientes_con_visita"]), "clientes ya usaron su tarjeta"))
med = A["regreso_dias"]["mediana"]
if med is not None:
    md = max(1, round(med))
    stats.append((f"{md} día{'s' if md != 1 else ''}", "tardan en volver los que regresan"))
if A["sin_estrenar"] > 0:
    stats.append((str(A["sin_estrenar"]), "tarjetas instaladas sin estrenar"))
else:
    stats.append((str(A["visitas"]), "visitas registradas con tarjeta"))

tile_d = f'border: 1px solid rgba(255,255,255,0.18); background: rgba(255,255,255,0.08); border-radius: 30px'
rf = ""
for letra, nom, preg in (("R", "RECENCIA", "¿Hace cuánto vino?"), ("F", "FRECUENCIA", "¿Cuántas veces ha venido?")):
    rf += (f'<div style="{tile_d}; padding: 28px"><div style="font-size: 64px; font-weight: 700; color: {MINT}; line-height: 1">{letra}</div>'
           f'<div style="margin-top: 8px; {LABEL}; color: {MUTED}">{nom}</div>'
           f'<div style="margin-top: 12px; font-size: 32px; font-weight: 600; line-height: 1.2">{preg}</div></div>\n')
st = "".join(f'<div style="{tile_d}; padding: 24px"><div style="font-size: 52px; font-weight: 700; line-height: 1">{e(big)}</div>'
             f'<div style="margin-top: 12px; font-size: 22px; line-height: 1.3; color: {MINT}">{e(sm)}</div></div>\n' for big, sm in stats)
s1 = HEAD.format(title="Qué es RFM") + ROOT.format(bg=INK, fg="#FFFFFF") + f"""
  <div style="display: flex; justify-content: space-between; align-items: center">
    <img src="{LOGO_W}" alt="GW Loyalty" style="width: 190px; height: 39.5px">
    <span style="font-size: 22px; font-weight: 500; letter-spacing: 0.06em; color: {MUTED}">01 / 03</span>
  </div>
  <div style="display: flex; margin-top: 32px"><span style="border: 1px solid rgba(255,255,255,0.18); border-radius: 999px; padding: 10px 28px; {LABEL}">PROPUESTA · SEGMENTOS RFM</span></div>
  <p style="margin: 20px 0 0; font-size: 34px; font-weight: 700">{e(A["negocio"])}</p>
  <h1 style="margin: 24px 0 0; font-size: 72px; line-height: 1.05; font-weight: 700; letter-spacing: -0.02em">Tu tarjeta ya sabe quién está <span style="color: {MINT}">por irse</span></h1>
  <p style="margin: 24px 0 0; font-size: 30px; line-height: 1.4; color: {MUTED}">Boomerang acomoda solo a cada cliente en un grupo según dos preguntas:</p>
  <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; margin-top: 32px">
{rf}  </div>
  <p style="margin: 28px 0 0; font-size: 28px; line-height: 1.4; color: {MUTED}">Cuando un cliente cambia de grupo, le llega un mensaje pensado para él. Sin que tú hagas nada.</p>
  <div style="margin-top: 40px; {LABEL}; color: {MUTED}">LO QUE VIMOS EN TU TARJETA</div>
  <div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 16px">
{st}  </div>
  {progress(1, True)}
</div>
""" + TAIL

# ---------------- Lamina 2 ----------------
labels = ["Recientes", "Enfriándose", "Por perderse"]
grid = ""
for i in range(3):
    grid += (f'<div style="display: flex; flex-direction: column; justify-content: center; padding-right: 8px">'
             f'<div style="font-size: 30px; font-weight: 700; line-height: 1.1">{rango(rec[i])}</div>'
             f'<div style="margin-top: 6px; font-size: 22px; color: {GREY}">{labels[i]}</div></div>\n')
    for j in range(3):
        c = cells[f"r{i}f{j}"]
        hot = c["key"] in A["urgentes"]
        bg, bd, sub = (MINT, "none", DEEP) if hot else ("#FFFFFF", "1px solid rgba(18,29,31,0.10)", GREY)
        grid += (f'<div style="background: {bg}; border: {bd}; border-radius: 30px; padding: 22px 24px; display: flex; flex-direction: column; justify-content: space-between; min-height: 170px; box-sizing: border-box">'
                 f'<div style="font-size: 64px; font-weight: 700; line-height: 1; color: {INK}">{c["clientes"]}</div>'
                 f'<div style="font-size: 22px; line-height: 1.25; font-weight: 500; color: {sub}">{e(c["nombre"])}</div></div>\n')
heads = "".join(f'<div style="{LABEL}; color: {GREY}">{h.upper()}</div>' for h in fr_lbl)
sin_tile = (f'<div style="background: {INK}; border-radius: 30px; padding: 22px 28px; display: flex; align-items: center; gap: 20px">'
            f'<div style="font-size: 52px; font-weight: 700; color: {MINT}; line-height: 1">{A["sin_estrenar"]}</div>'
            f'<div style="font-size: 22px; line-height: 1.3; color: #FFFFFF">instalaron la tarjeta y aún no la estrenan</div></div>')
s2 = HEAD.format(title="Tus clientes hoy") + ROOT.format(bg=CREAM, fg=INK) + f"""
  <div style="display: flex; justify-content: space-between; align-items: center">
    <span style="border: 1px solid rgba(18,29,31,0.15); border-radius: 999px; padding: 10px 28px; {LABEL}">TUS CLIENTES HOY</span>
    <span style="font-size: 22px; font-weight: 500; letter-spacing: 0.06em; color: {GREY}">02 / 03</span>
  </div>
  <h1 style="margin: 40px 0 0; font-size: 64px; line-height: 1.05; font-weight: 700; letter-spacing: -0.02em">Así quedan tus clientes <span style="color: {FOREST}">en 9 grupos</span></h1>
  <p style="margin: 20px 0 0; font-size: 28px; line-height: 1.4; color: {GREY}">Con los rangos que proponemos para {e(A["negocio"])}. En verde, los que hay que reactivar ya.</p>
  <div style="display: grid; grid-template-columns: 180px repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 36px">
    <div></div>{heads}
{grid}  </div>
  <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 24px">
    {sin_tile}
    <div style="background: #FFFFFF; border: 1px solid rgba(18,29,31,0.10); border-radius: 30px; padding: 22px 28px; display: flex; align-items: center">
      <div style="font-size: 22px; line-height: 1.3; color: {GREY}">Después de {R["inactivo_despues"]} días sin venir, el cliente pasa a <b style="color: {INK}">Inactivos</b></div>
    </div>
  </div>
  {progress(2, False)}
</div>
""" + TAIL

# ---------------- Lamina 3 ----------------
n_aut = len([k for k, v in C.get("segmentos", {}).items() if v]) + len([k for k, v in C.get("extras", {}).items() if v])
env = C.get("envios", {})
aud = []
if A["sin_estrenar"] and env.get("sin_estrenar"):
    aud.append(f'a las {A["sin_estrenar"]} tarjetas sin estrenar')
n_enf = sum(cells[k]["clientes"] for k in ("r1f0", "r1f1", "r1f2", "r2f0", "r2f1", "r2f2"))
if n_enf and env.get("enfriandose"):
    aud.append(f"a los {n_enf} clientes que se están enfriando")
cuando = C.get("cuando", "")
steps = [("Ajustar los grupos a " + A["negocio"], f'{rec[0][0]}–{rec[0][1]}, {rec[1][0]}–{rec[1][1]} y {rec[2][0]}–{rec[2][1]} días · 1, 2–{fr[1][1]} y {fr[2][0]}+ visitas'),
         (f"{len(aud)} envío{'s' if len(aud) != 1 else ''} único{'s' if len(aud) != 1 else ''}", ((" y ".join(aud)).capitalize() + (f", {cuando}" if cuando else "")).rstrip(".") + "."),
         (f"Activar {n_aut} mensajes automáticos", "Uno por grupo: cada cliente recibe el suyo al entrar")]
if not aud:
    steps.pop(1)
sh = ""
for k, (t, s) in enumerate(steps, 1):
    sh += (f'<div style="display: flex; gap: 24px; align-items: flex-start">'
           f'<div style="flex: 0 0 56px; width: 56px; height: 56px; border-radius: 999px; background: {INK}; color: #FFFFFF; display: flex; align-items: center; justify-content: center; font-size: 26px; font-weight: 700">{k}</div>'
           f'<div style="flex: 1; min-width: 0"><div style="font-size: 32px; font-weight: 700; line-height: 1.2">{e(t)}</div>'
           f'<div style="margin-top: 6px; font-size: 24px; line-height: 1.35; color: {GREY}">{e(s)}</div></div></div>\n')
ex_key = A["urgentes"][0] if A["urgentes"] else "r1f0"
ex_msg = clean(C.get("segmentos", {}).get(ex_key, ""))
ex = ""
if ex_msg:
    ex = (f'<div style="margin-top: 28px; background: {INK}; border-radius: 30px; padding: 24px 32px">'
          f'<div style="{LABEL}; color: {MUTED}">EJEMPLO · {e(cells[ex_key]["nombre"].upper())}</div>'
          f'<div style="margin-top: 10px; font-size: 28px; line-height: 1.35; color: #FFFFFF">“{e(ex_msg)}”</div></div>')
dec = ""
ds = [x for x in C.get("decisiones", []) if x.get("pregunta")][:3]
if len(ds) == 3:
    ex = ""
if ds:
    dec = f'<div style="margin-top: 24px; {LABEL}; color: {GREY}">{["UNA DECISIÓN TUYA", "DOS DECISIONES TUYAS", "TRES DECISIONES TUYAS"][len(ds) - 1]}</div><div style="display: flex; flex-direction: column; gap: 16px; margin-top: 14px">'
    for x in ds:
        dec += (f'<div style="background: {CREAM}; border: 1px solid rgba(18,29,31,0.10); border-radius: 30px; padding: 20px 28px; display: flex; align-items: center; gap: 24px">'
                f'<div style="flex: 1; min-width: 0; font-size: 24px; line-height: 1.3; font-weight: 500">{e(x["pregunta"])}</div>'
                f'<span style="border: 1px solid rgba(18,29,31,0.25); border-radius: 999px; padding: 8px 26px; font-size: 22px; font-weight: 600">SÍ</span>'
                f'<span style="border: 1px solid rgba(18,29,31,0.25); border-radius: 999px; padding: 8px 26px; font-size: 22px; font-weight: 600">NO</span></div>')
    dec += "</div>"
s3 = HEAD.format(title="Lo que necesitamos aprobar") + ROOT.format(bg="#FFFFFF", fg=INK) + f"""
  <div style="display: flex; justify-content: space-between; align-items: center">
    <img src="{LOGO_T}" alt="GW Loyalty" style="width: 190px; height: 39.5px">
    <span style="font-size: 22px; font-weight: 500; letter-spacing: 0.06em; color: {GREY}">03 / 03</span>
  </div>
  <h1 style="margin: 36px 0 0; font-size: 64px; line-height: 1.05; font-weight: 700; letter-spacing: -0.02em">Lo que necesitamos <span style="color: {FOREST}">que apruebes</span></h1>
  <p style="margin: 16px 0 0; font-size: 26px; line-height: 1.4; color: {GREY}">Nosotros lo configuramos. Tu equipo solo escanea como siempre.</p>
  <div style="display: flex; flex-direction: column; gap: 22px; margin-top: 28px">
{sh}  </div>
  {ex}
  {dec}
  <div style="position: absolute; left: 60px; right: 60px; bottom: 80px; background: {MINT}; border-radius: 999px; height: 76px; display: flex; align-items: center; justify-content: center">
    <span style="font-size: 28px; font-weight: 700; color: {INK}">Responde con tu “sí” y lo dejamos funcionando</span>
  </div>
</div>
""" + TAIL

for name, html in (("Main.dc.html", s1), ("Segmentos.dc.html", s2), ("Aprobacion.dc.html", s3)):
    open(os.path.join(OUT, name), "w").write(html)
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
canvas = {"v": 3, "createdOnFiles": {"v": 1, "at": now}, "title": f'{A["negocio"]} · Propuesta de segmentos RFM', "launch": {"view": "canvas"}, "pages": [],
          "boards": {"Main.dc.html": {"x": 0, "y": 0, "w": 1080, "h": 1350, "title": "01 · Qué es RFM"},
                     "Segmentos.dc.html": {"x": 1160, "y": 0, "w": 1080, "h": 1350, "title": "02 · Tus clientes hoy"},
                     "Aprobacion.dc.html": {"x": 2320, "y": 0, "w": 1080, "h": 1350, "title": "03 · Lo que necesitamos aprobar"}},
          "order": ["Main.dc.html", "Segmentos.dc.html", "Aprobacion.dc.html"], "notes": {},
          "designSystems": [{"title": "DISEÑO GWL", "namespace": "gwl", "artifact": "https://claude.ai/artifact/Kn3t2wrziUNce3G4xTJ3x2", "version": None, "copiedAt": now}]}
json.dump(canvas, open(os.path.join(OUT, "canvas.json"), "w"), ensure_ascii=False)
print("ok", OUT)
