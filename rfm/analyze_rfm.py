"""Analisis RFM de una cuenta de Boomerangme a partir de las operaciones del MCP.

Uso:
  python3 analyze_rfm.py --ops <archivos...> --out rfm_<slug>.json \
      --negocio "Taco Rico" --company-id 275652 --template-id 1352763 \
      [--tiers 2,6,9] [--min 99] [--owner-phone 52...] [--exclude 52...,52...] \
      [--today 2026-12-09] [--tz America/Mexico_City]

--ops acepta los archivos que guarda la herramienta list_operations cuando la
respuesta es grande (JSON con "items" o la envoltura [{"type":"text","text":...}]).
Imprime solo un resumen corto; el JSON completo queda en --out.
"""
import argparse, json, math, re, sys
import pandas as pd

# Mapeo inferido de la cuadricula 3x3 a los segmentos RFM de Boomerangme
# (renglon = recencia, columna = frecuencia). Validado con conteos en Taco Rico
# para la columna "1 visita"; el resto se infiere por el orden de ids. La skill 2
# lo verifica con conteos antes de crear automatizaciones.
BOOMERANG = [["RfmNovice", "RfmPromising", "RfmChampions"],
             ["RfmHibernating", "RfmAtRisk", "RfmNeedsAttention"],
             ["RfmAboutToSleep", "RfmCantLoseThem", "RfmLoyal"]]
ROWS = ["Recientes", "Enfriandose", "Por perderse"]
ROWS_ES = ["recientes", "enfriándose", "por perderse"]
COLS_ES = ["Nuevos", "Repetidores", "Fans"]


def load_ops(paths):
    items = []
    for p in paths:
        raw = json.load(open(p))
        if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "text" in raw[0]:
            raw = json.loads(raw[0]["text"])
        if isinstance(raw, dict):
            raw = raw.get("items", [])
        items.extend(raw)
    seen, out = set(), []
    for it in items:
        if it.get("id") in seen:
            continue
        seen.add(it.get("id"))
        out.append(it)
    return out


def _num(s):
    m = re.search(r"\$\s?(\d[\d,]*)|m[ií]nim[oa][^\d]{0,15}(\d[\d,]*)", s or "", re.I)
    return float((m.group(1) or m.group(2)).replace(",", "")) if m else 0.0


def parse_tarjeta(path, template_id):
    """Lee la tarjeta: un tarjeta.json corto (ver SKILL) o la salida cruda de list_templates/get_template."""
    raw = json.load(open(path))
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "text" in raw[0]:
        raw = json.loads(raw[0]["text"])
    if isinstance(raw, dict) and "tipo" in raw:
        return raw
    items = raw.get("items", [raw]) if isinstance(raw, dict) else raw
    t = next((i for i in items if i.get("id") == template_id), None) or next((i for i in items if i.get("isActive")), items[0])
    m, wb, rp = t.get("mechanics", {}), t.get("welcomeBonuses", {}), t.get("referralProgram", {})
    unidad = "sello" if t["type"] == "stamp" else "punto"
    k = "stamps" if unidad == "sello" else "points"
    rec = []
    if t["type"] == "stamp":
        desc = (m.get("reward") or {}).get("description", "")
        prem = {int(a): b.strip() for a, b in re.findall(r"(\d+)\s*=\s*([^|\n]+)", desc)}
        for s in str((m.get("reward") or {}).get("stamps") or m.get("stampsForReward") or "").split(","):
            if s.strip().isdigit():
                rec.append(dict(umbral=int(s), premio=prem.get(int(s), (m.get("reward") or {}).get("name") or "")))
    fb = [f for f in t.get("feedbackLinks", []) if "google" in (f.get("serviceName") or "").lower() or f.get("serviceId") == 8]
    sc = m.get("scanner", {})
    return dict(
        tipo=t["type"], nombre=t.get("name"), unidad=unidad, recompensas=rec,
        niveles_cashback=[dict(nombre=r.get("name"), pct=float(r.get("cashbackPercent") or r.get("discountPercent") or 0), umbral=r.get("threshold")) for r in m.get("ranges", [])],
        minimo=_num(t.get("usageDescription")) or _num((t.get("legal", {}).get("termsOfUse") or {}).get("text")),
        pide_monto=bool(sc.get("requirePurchaseSum")), limite_sellos_dia=int(sc.get("stampAccrualLimitPerDay") or 0),
        happy_hours=len(m.get("happyHours") or []),
        referidos=dict(activo=bool(rp.get("enabled")), invita=(rp.get("referrer") or {}).get(k, 0), invitado=(rp.get("referral") or {}).get(k, 0)),
        resena=dict(activo=bool(fb), link=fb[0]["link"] if fb else "", bono=(wb.get("feedback") or {}).get(k, 0)),
        cumpleanos_bono=(wb.get("birthday") or {}).get(k, 0),
        cupon_bienvenida=m.get("firstVisitDiscount") or "")


def sugerencias(T, alertas_rafagas, dia_flojo_pct):
    """Ajustes de configuracion de la tarjeta que vale la pena proponer al dueno."""
    s, u = [], T.get("unidad", "sello")
    if not T["referidos"]["activo"]:
        s.append(dict(id="activar_referidos", texto=f"Activar referidos: 1 {u} para quien invita y 1 para el invitado" if u == "sello" else "Activar referidos con puntos para quien invita y para el invitado"))
    elif not (T["referidos"]["invita"] or T["referidos"]["invitado"]):
        s.append(dict(id="premiar_referidos", texto="Referidos está activo pero sin premio: darle algo a quien invita y al invitado"))
    if not T["resena"]["activo"]:
        s.append(dict(id="agregar_resena", texto="Agregar el link de reseñas de Google a la tarjeta para pedir reseñas"))
    elif not T["resena"]["bono"]:
        s.append(dict(id="bono_resena", texto=f"Dar un bono por dejar reseña en Google"))
    if not T.get("cumpleanos_bono"):
        s.append(dict(id="bono_cumple", texto="Dar un regalo de cumpleaños en la tarjeta"))
    if T["tipo"] == "stamp" and T.get("minimo") and not T.get("pide_monto"):
        s.append(dict(id="pedir_monto", texto="Pedir el monto en el escáner para respetar el mínimo de compra"))
    if T["tipo"] == "stamp" and not T.get("limite_sellos_dia") and alertas_rafagas:
        s.append(dict(id="limite_sellos", texto="Limitar a 1 sello por día (hubo varias visitas seguidas en la misma tarjeta)"))
    if not T.get("happy_hours") and dia_flojo_pct < 40 and T["tipo"] in ("stamp", "cashback", "reward", "discount"):
        s.append(dict(id="happy_hour", texto="Happy hour en el día más flojo (doble " + ("sello" if T["tipo"] == "stamp" else "cashback/puntos") + ")"))
    return s


def load_excel(path, tz):
    """Excel de transacciones del Agency View -> mismas columnas que las operaciones del MCP."""
    e = pd.read_excel(path)
    col = {c.strip().lower(): c for c in e.columns}
    def pick(*names, contains=None):
        for n in names:
            if n in col:
                return col[n]
        if contains:
            for k, c in col.items():
                if all(w in k for w in contains):
                    return c
        return None
    need = {"Created at": pick("created at"), "Operation": pick("operation"), "Phone": pick("phone")}
    falta = [k for k, v in need.items() if v is None]
    if falta:
        sys.exit(f"El Excel no trae las columnas {falta}; columnas encontradas: {list(e.columns)}")
    t = pd.to_datetime(e[need["Created at"]])
    t = t.dt.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward") if t.dt.tz is None else t.dt.tz_convert(tz)
    nm, ln = pick("name", "first name"), pick("last name", "surname")
    ps, am = pick("purchase sum"), pick("amount")
    tpl = pick("template id", "template", contains=["template"])
    card = pick("card id", "card number", "serial number", contains=["card"])
    ph = e[need["Phone"]].astype(str).str.replace(r"\.0$", "", regex=True)
    d = pd.DataFrame(dict(
        id=range(len(e)), t=t, ev=e[need["Operation"]].astype(str).str.strip(), ph=ph,
        nombre=((e[nm].fillna("").astype(str) if nm else "") + " " + (e[ln].fillna("").astype(str) if ln else "")).str.replace(r"\s+", " ", regex=True).str.strip() if nm or ln else "",
        purchaseSum=pd.to_numeric(e[ps], errors="coerce").fillna(0) if ps else 0.0,
        amount=pd.to_numeric(e[am], errors="coerce").fillna(0) if am else 0.0,
        templateId=e[tpl] if tpl else None,
        cardId=e[card].astype(str) if card else ph))
    return d.dropna(subset=["t"])


def modo_ligero(x, T):
    """Sin transacciones: usa los conteos RFM que Boomerang ya calcula (con la configuración actual de la cuenta)."""
    raw = json.load(open(x.segmentos))
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "text" in raw[0]:
        raw = json.loads(raw[0]["text"])
    cnt = {s["name"]: s.get("customersCount", 0) for s in (raw.get("items", []) if isinstance(raw, dict) else raw)}
    r = [int(v) for v in x.rangos.split(",")]
    tiers = sorted(int(t) for t in x.tiers.split(",") if t.strip())
    ref = tiers[1] if len(tiers) >= 2 else (tiers[0] if tiers else 6)
    fmid = max(3, math.ceil(ref / 2))
    nombres = [["Nuevos recientes", "Repetidores activos", "Fans activos"]] + [[f"{COLS_ES[j]} {ROWS_ES[i]}" for j in range(3)] for i in (1, 2)]
    grid = [[dict(key=f"r{i}f{j}", nombre=nombres[i][j], clientes=int(cnt.get(BOOMERANG[i][j], 0)), boomerang=BOOMERANG[i][j]) for j in range(3)] for i in range(3)]
    cand = [c for row in grid[1:] for c in row if c["clientes"] > 0]
    out = dict(modo="ligero", fuente="segmentos", negocio=x.negocio, company_id=x.company_id, template_id=x.template_id,
               fecha_corte=str(pd.Timestamp(x.today).date() if x.today else pd.Timestamp.now().date()),
               clientes_rfm=int(sum(c["clientes"] for row in grid for c in row)), tarjetas_instaladas=int(cnt.get("LoyaltyCardStatusInstalled", 0)),
               sin_estrenar=None, sin_estrenar_tarjetas=[], retencion={}, regreso_dias={},
               rangos=dict(recencia=[[0, r[0]], [r[0] + 1, r[1]], [r[1] + 1, r[2]]], frecuencia=[[1, 1], [2, fmid], [fmid + 1, None]], inactivo_despues=r[2]),
               cuadricula=grid, inactivos=int(cnt.get("RfmInactive", 0)), urgentes=[c["key"] for c in sorted(cand, key=lambda c: -c["clientes"])[:3]],
               tarjeta=T, sugerencias_config=sugerencias(T, [], 100), cumpleanos_mes=int(cnt.get("CommunicationBirthdaysCurrentMonth", 0)),
               warnings=["modo ligero: sin transacciones no hay retención, días de regreso, alertas ni horas pico",
                         "los conteos son los de la configuración RFM actual de la cuenta, no los de los rangos propuestos (rangos estándar por giro)"])
    json.dump(out, open(x.out, "w"), ensure_ascii=False, indent=1)
    s = {k: out[k] for k in ["negocio", "modo", "clientes_rfm", "tarjetas_instaladas", "rangos", "inactivos", "urgentes", "sugerencias_config", "warnings"]}
    s["cuadricula"] = [[f'{c["nombre"]}: {c["clientes"]}' for c in row] for row in grid]
    s["tarjeta"] = {k: v for k, v in T.items() if k != "resena"} | {"resena": {k: v for k, v in T["resena"].items() if k != "link"}}
    print(json.dumps(s, ensure_ascii=False, indent=1))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--ops", nargs="*", default=[], help="archivos guardados de list_operations")
    a.add_argument("--excel", default="", help="Excel de transacciones del Agency View (cuentas con historial largo)")
    a.add_argument("--segmentos", default="", help="salida de list_segments: modo ligero, sin transacciones")
    a.add_argument("--rangos", default="10,21,45", help="recencia por defecto en modo ligero o con pocos datos")
    a.add_argument("--out", required=True)
    a.add_argument("--negocio", required=True)
    a.add_argument("--company-id", type=int)
    a.add_argument("--template-id", type=int)
    a.add_argument("--tarjeta", default="", help="tarjeta.json corto o salida cruda de list_templates/get_template")
    a.add_argument("--tiers", default="")
    a.add_argument("--min", type=float, default=0)
    a.add_argument("--owner-phone", default="")
    a.add_argument("--exclude", default="")
    a.add_argument("--today", default=None)
    a.add_argument("--tz", default="America/Mexico_City")
    x = a.parse_args()
    T = parse_tarjeta(x.tarjeta, x.template_id) if x.tarjeta else dict(tipo="stamp", unidad="sello", recompensas=[], niveles_cashback=[], minimo=0,
        referidos=dict(activo=False, invita=0, invitado=0), resena=dict(activo=False, link="", bono=0), cumpleanos_bono=0, happy_hours=0)
    if not x.tiers and T.get("recompensas"):
        x.tiers = ",".join(str(r["umbral"]) for r in T["recompensas"])
    if not x.min and T.get("minimo"):
        x.min = float(T["minimo"])

    if x.excel:
        d = load_excel(x.excel, x.tz)
        fuente = "excel"
    elif x.ops:
        d = pd.DataFrame(load_ops(x.ops))
        if d.empty:
            sys.exit("Sin operaciones: revisa los archivos de --ops")
        d["t"] = pd.to_datetime(d.createdAt, utc=True).dt.tz_convert(x.tz)
        d["ev"] = d.eventName.str.strip()
        d["ph"] = d.customer.apply(lambda c: (c or {}).get("phone"))
        d["nombre"] = d.customer.apply(lambda c: " ".join(filter(None, [((c or {}).get("firstName") or "").strip(), ((c or {}).get("surname") or "").strip()])))
        fuente = "api"
    elif x.segmentos:
        return modo_ligero(x, T)
    else:
        sys.exit("Falta --ops, --excel o --segmentos")
    now = pd.Timestamp(x.today, tz=x.tz) + pd.Timedelta(hours=12) if x.today else pd.Timestamp.now(tz=x.tz)

    excl = {p for p in ([x.owner_phone] + x.exclude.split(",")) if p}
    v_all = d[d.ev == "Visit logged"].sort_values("t")
    v_all = v_all.assign(day=v_all.t.dt.date)

    # ---------- Alertas (sobre todas las visitas, incluido el dueno) ----------
    med = float(v_all.purchaseSum.median()) if len(v_all) else 0
    big = v_all[v_all.purchaseSum > 5 * med] if med else v_all.iloc[0:0]
    vv = v_all.sort_values(["cardId", "t"]).copy()
    vv["dt"] = vv.groupby("cardId").t.diff().dt.total_seconds() / 60
    bursts = []
    for (card, day), g in vv.groupby(["cardId", "day"]):
        if (g.dt <= 10).any():
            r = g.iloc[0]
            bursts.append(dict(nombre=r.nombre, telefono=r.ph, tarjeta=card, fecha=str(day), visitas=int(len(g)),
                               monto=float(g.purchaseSum.sum()), dueno=r.ph in excl))
    st = d[d.ev == "Stamps earned"]
    bajo_min = st[(st.purchaseSum < x.min) & (~st.ph.isin(excl))] if x.min else st.iloc[0:0]
    multi = st[st.amount > 1]

    # ---------- Visitas reales: sin excluidos y 1 por cliente por dia ----------
    v = v_all[~v_all.ph.isin(excl)].drop_duplicates(["ph", "day"])
    g = v.groupby("ph").agg(n=("t", "size"), first=("t", "min"), last=("t", "max"))
    g["edad"] = (now - g["first"]).dt.days
    g["dias"] = (now - g["last"]).dt.days
    gaps = v.groupby("ph").t.apply(lambda s: (s.iloc[1] - s.iloc[0]).days if len(s) > 1 else None).dropna()
    g["ret14"] = v.groupby("ph").t.apply(lambda s: len(s) > 1 and (s.iloc[1] - s.iloc[0]).days <= 14)
    coh = g[g.edad >= 14]

    # ---------- Rangos propuestos ----------
    warn = []
    hist_days = int((now - v.t.min()).days) if len(v) else 0
    if x.rangos != "10,21,45" or len(gaps) < 8:
        r1 = int(x.rangos.split(",")[0])
        if len(gaps) < 8:
            warn.append(f"pocos clientes que regresaron (<8): rangos de recencia por defecto {x.rangos}")
    else:
        r1 = int(min(21, max(7, math.ceil(gaps.quantile(0.9)))))
    r2 = 2 * r1 + 1
    r3 = max(45, 2 * r2 + 3)
    tiers = sorted(int(t) for t in x.tiers.split(",") if t.strip())
    ref = tiers[1] if len(tiers) >= 2 else (tiers[0] if tiers else 6)
    fmid = max(3, math.ceil(ref / 2))
    rbins, fbins = [-1, r1, r2, r3], [0, 1, fmid, 10 ** 6]
    g["R"] = pd.cut(g.dias, rbins, labels=False)
    g["F"] = pd.cut(g.n, fbins, labels=False)
    grid = []
    for i in range(3):
        row = []
        for j in range(3):
            n = int(((g.R == i) & (g.F == j)).sum())
            row.append(dict(key=f"r{i}f{j}", nombre=f"{COLS_ES[j]} {ROWS_ES[i]}" if not (i == 0 and j > 0) else ["", "Repetidores activos", "Fans activos"][j],
                            clientes=n, boomerang=BOOMERANG[i][j]))
        grid.append(row)
    grid[0][0]["nombre"] = "Nuevos recientes"
    inactivos = int((g.dias > r3).sum())
    cand = [c for row in grid[1:] for c in row if c["clientes"] > 0]
    urg = [c["key"] for c in sorted(cand, key=lambda c: -c["clientes"])[:3]]

    # ---------- Tarjetas sin estrenar ----------
    inst = d[d.ev == "Card installed"]
    con_visita = set(v_all.ph)
    sin = inst[~inst.ph.isin(con_visita) & ~inst.ph.isin(excl)].drop_duplicates("ph")
    borradas = set(d[d.ev == "Card deleted from device"].cardId)
    sin = sin[~sin.cardId.isin(borradas)]

    # ---------- Habitos ----------
    dias_sem = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    wd = v.t.dt.weekday.value_counts().reindex(range(7), fill_value=0)
    hr = v.t.dt.hour.value_counts().sort_index()
    top_h = hr.sort_values(ascending=False).head(3).index.tolist()
    dia_flojo_pct = float(wd.min() / max(1e-9, wd.mean()) * 100)

    if hist_days < 45:
        warn.append(f"historial corto ({hist_days} dias): tomalo como primera lectura")
    if x.owner_phone and x.owner_phone not in set(d.ph):
        warn.append("el telefono del dueno no aparece en las operaciones")
    rec = d[d.ev.str.startswith("Rewards")]
    out = dict(
        modo="completo", fuente=fuente,
        negocio=x.negocio, company_id=x.company_id, template_id=x.template_id, fecha_corte=str(now.date()),
        historial_dias=hist_days, primera_visita=str(v.t.min().date()) if len(v) else None,
        visitas=int(len(v)), ingresos=float(v.purchaseSum.sum()), ticket=float(v.purchaseSum.mean()) if len(v) else 0,
        clientes_con_visita=int(len(g)), tarjetas_instaladas=int(inst.ph.nunique()), sin_estrenar=int(len(sin)),
        sin_estrenar_tarjetas=sin.cardId.tolist(),
        retencion=dict(total_pct=round(float((g.n > 1).mean() * 100), 1) if len(g) else 0,
                       regresaron=int((g.n > 1).sum()),
                       cohorte_14d=int(len(coh)), cohorte_14d_regresaron_14d=int(coh.ret14.sum()),
                       cohorte_14d_pct=round(float(coh.ret14.mean() * 100), 1) if len(coh) else None,
                       peso_visitas_recurrentes_pct=round(float(v.ph.isin(g[g.n > 1].index).mean() * 100), 1) if len(v) else 0),
        regreso_dias=dict(n=int(len(gaps)), mediana=float(gaps.median()) if len(gaps) else None,
                          p75=float(gaps.quantile(.75)) if len(gaps) else None, max=float(gaps.max()) if len(gaps) else None),
        rangos=dict(recencia=[[0, r1], [r1 + 1, r2], [r2 + 1, r3]], frecuencia=[[1, 1], [2, fmid], [fmid + 1, None]], inactivo_despues=r3),
        cuadricula=grid, inactivos=inactivos, urgentes=urg,
        tarjeta=T, sugerencias_config=sugerencias(T, [b for b in bursts if not b["dueno"]], dia_flojo_pct),
        eventos={k: int(n) for k, n in d.ev.value_counts().items()},
        recompensas=dict(niveles=tiers, ganadas=int((rec.ev == "Rewards earned").sum()), canjeadas=int((rec.ev == "Rewards redeemed").sum()),
                         puntos_ganados=float(d[d.ev.str.contains("Points earned|Cashback", case=False)].amount.sum()),
                         puntos_usados=float(d[d.ev.str.contains("Points (?:used|spent|redeemed|withdrawn|subtracted)|Payment by points", case=False, regex=True)].amount.abs().sum()),
                         cupones_canjeados=int(d.ev.str.startswith("Coupon redeemed").sum())),
        referidos=dict(compartidas=int((d.ev == "Shared card").sum()), convertidos=int((d.ev == "Stamps added by referral program").sum() // 2)),
        habitos=dict(dia_fuerte=dias_sem[int(wd.idxmax())], dia_flojo=dias_sem[int(wd.idxmin())], visitas_por_dia={dias_sem[i]: int(wd[i]) for i in range(7)},
                     horas_pico=[int(h) for h in top_h], pct_en_horas_pico=round(float(hr[top_h].sum() / max(1, hr.sum()) * 100), 1)),
        alertas=dict(rafagas=bursts, montos_altos=[dict(nombre=r.nombre, fecha=str(r.t.date()), monto=float(r.purchaseSum)) for r in big.itertuples()],
                     sellos_bajo_minimo=int(len(bajo_min)), sellos_multiples=[dict(nombre=r.nombre, fecha=str(r.t.date()), sellos=int(r.amount)) for r in multi.itertuples()],
                     mediana_compra=med),
        warnings=warn)
    json.dump(out, open(x.out, "w"), ensure_ascii=False, indent=1, default=str)

    # Resumen corto para la conversacion (sin listas largas)
    s = {k: out[k] for k in ["negocio", "historial_dias", "visitas", "clientes_con_visita", "tarjetas_instaladas", "sin_estrenar", "retencion", "regreso_dias", "rangos", "inactivos", "urgentes", "recompensas", "referidos", "habitos", "sugerencias_config", "warnings"]}
    s["tarjeta"] = {k: v for k, v in T.items() if k not in ("resena",)} | {"resena": {k: v for k, v in T["resena"].items() if k != "link"}}
    s["cuadricula"] = [[f'{c["nombre"]}: {c["clientes"]}' for c in row] for row in grid]
    s["alertas"] = dict(rafagas=[f'{b["nombre"]} {b["fecha"]}: {b["visitas"]} visitas ${b["monto"]:,.0f}' + (" (dueno/excluido)" if b["dueno"] else "") for b in bursts],
                        montos_altos=out["alertas"]["montos_altos"][:5], sellos_bajo_minimo=out["alertas"]["sellos_bajo_minimo"],
                        sellos_multiples=len(out["alertas"]["sellos_multiples"]))
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
