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
import argparse, json, math, sys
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


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--ops", nargs="+", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--negocio", required=True)
    a.add_argument("--company-id", type=int)
    a.add_argument("--template-id", type=int)
    a.add_argument("--tiers", default="")
    a.add_argument("--min", type=float, default=0)
    a.add_argument("--owner-phone", default="")
    a.add_argument("--exclude", default="")
    a.add_argument("--today", default=None)
    a.add_argument("--tz", default="America/Mexico_City")
    x = a.parse_args()

    d = pd.DataFrame(load_ops(x.ops))
    if d.empty:
        sys.exit("Sin operaciones: revisa los archivos de --ops")
    d["t"] = pd.to_datetime(d.createdAt, utc=True).dt.tz_convert(x.tz)
    d["ev"] = d.eventName.str.strip()
    d["ph"] = d.customer.apply(lambda c: (c or {}).get("phone"))
    d["nombre"] = d.customer.apply(lambda c: " ".join(filter(None, [((c or {}).get("firstName") or "").strip(), ((c or {}).get("surname") or "").strip()])))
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
    if len(gaps) >= 8:
        r1 = int(min(21, max(7, math.ceil(gaps.quantile(0.9)))))
    else:
        r1 = 10
        warn.append("pocos clientes que regresaron (<8): rangos de recencia por defecto 10/21/45")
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

    if hist_days < 45:
        warn.append(f"historial corto ({hist_days} dias): tomalo como primera lectura")
    if x.owner_phone and x.owner_phone not in set(d.ph):
        warn.append("el telefono del dueno no aparece en las operaciones")
    rec = d[d.ev.str.startswith("Rewards")]
    out = dict(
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
        recompensas=dict(niveles=tiers, ganadas=int((rec.ev == "Rewards earned").sum()), canjeadas=int((rec.ev == "Rewards redeemed").sum())),
        referidos=dict(compartidas=int((d.ev == "Shared card").sum()), convertidos=int((d.ev == "Stamps added by referral program").sum() // 2)),
        habitos=dict(dia_fuerte=dias_sem[int(wd.idxmax())], dia_flojo=dias_sem[int(wd.idxmin())], visitas_por_dia={dias_sem[i]: int(wd[i]) for i in range(7)},
                     horas_pico=[int(h) for h in top_h], pct_en_horas_pico=round(float(hr[top_h].sum() / max(1, hr.sum()) * 100), 1)),
        alertas=dict(rafagas=bursts, montos_altos=[dict(nombre=r.nombre, fecha=str(r.t.date()), monto=float(r.purchaseSum)) for r in big.itertuples()],
                     sellos_bajo_minimo=int(len(bajo_min)), sellos_multiples=[dict(nombre=r.nombre, fecha=str(r.t.date()), sellos=int(r.amount)) for r in multi.itertuples()],
                     mediana_compra=med),
        warnings=warn)
    json.dump(out, open(x.out, "w"), ensure_ascii=False, indent=1, default=str)

    # Resumen corto para la conversacion (sin listas largas)
    s = {k: out[k] for k in ["negocio", "historial_dias", "visitas", "clientes_con_visita", "tarjetas_instaladas", "sin_estrenar", "retencion", "regreso_dias", "rangos", "inactivos", "urgentes", "recompensas", "referidos", "habitos", "warnings"]}
    s["cuadricula"] = [[f'{c["nombre"]}: {c["clientes"]}' for c in row] for row in grid]
    s["alertas"] = dict(rafagas=[f'{b["nombre"]} {b["fecha"]}: {b["visitas"]} visitas ${b["monto"]:,.0f}' + (" (dueno/excluido)" if b["dueno"] else "") for b in bursts],
                        montos_altos=out["alertas"]["montos_altos"][:5], sellos_bajo_minimo=out["alertas"]["sellos_bajo_minimo"],
                        sellos_multiples=len(out["alertas"]["sellos_multiples"]))
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
