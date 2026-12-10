// Arma las 3 láminas (1080x1350, estilo de los reportes GW Loyalty) de la propuesta RFM.
// Uso: node build_pptx.js rfm_<slug>.json copy_<slug>.json Propuesta_RFM_<slug>.pptx
// Necesita logo_blanco.png y logo_tinta.png en la carpeta actual.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const A = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const C = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const OUT = process.argv[4] || "propuesta_rfm.pptx";

const INK = "121D1F", MINT = "6CCAA8", DEEP = "243F3A", FOREST = "3C6E5F", GREY = "616161";
const WHITE = "FFFFFF", CREAM = "F7F9F4", MUTED = "ACB0B1";
const F = "Poppins", FM = "Poppins Medium";
const px = (v) => v / 96, pt = (v) => v * 0.75;
const EMOJI = /[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE0F}\u{200D}]/gu;
const clean = (s) => (s || "").replace(EMOJI, "").replace(/\s{2,}/g, " ").trim();
const lines = (s, size, w, k = 0.56) => Math.max(1, Math.ceil((s.length * size * k) / w));

const pres = new pptxgen();
pres.defineLayout({ name: "IG45", width: px(1080), height: px(1350) });
pres.layout = "IG45";
pres.title = `${A.negocio} · Propuesta de segmentos RFM`;
pres.author = "GW Loyalty";

function text(s, str, o) {
  s.addText(str, {
    x: px(o.x), y: px(o.y), w: px(o.w), h: px(o.h), fontFace: o.font || F, fontSize: pt(o.size),
    color: o.color || INK, bold: !!o.bold, align: o.align || "left", valign: o.valign || "top", margin: 0,
    isTextBox: true, charSpacing: o.cs || 0, lineSpacingMultiple: o.lh || 1.0, fit: "none", wrap: true,
  });
}
function box(s, o) {
  const opts = { x: px(o.x), y: px(o.y), w: px(o.w), h: px(o.h) };
  if (o.radius) opts.rectRadius = px(Math.min(o.radius, o.h / 2));
  opts.fill = o.fill ? { color: o.fill, transparency: o.ft || 0 } : { type: "none" };
  opts.line = o.line ? { color: o.line, width: pt(1), transparency: o.lt || 0 } : { type: "none" };
  s.addShape(o.radius ? pres.ShapeType.roundRect : pres.ShapeType.rect, opts);
}
function pill(s, label, o) {
  box(s, { x: o.x, y: o.y, w: o.w, h: o.h, radius: o.h / 2, fill: o.fill, line: o.line, lt: o.lt });
  text(s, label, { x: o.x, y: o.y, w: o.w, h: o.h, size: o.size || 20, font: o.bold ? F : FM, bold: !!o.bold, color: o.color, align: "center", valign: "middle", cs: o.cs ?? 1.3 });
}
function logo(s, path) { if (fs.existsSync(path)) s.addImage({ path, x: px(60), y: px(80), w: px(190), h: px(39.5) }); }
function counter(s, n, dark) { text(s, `0${n} / 03`, { x: 820, y: 88, w: 200, h: 30, size: 22, font: FM, color: dark ? MUTED : GREY, align: "right", valign: "middle", cs: 1.3 }); }
function progress(s, n, dark) {
  for (let i = 1; i <= 3; i++) box(s, { x: 60 + (i - 1) * 74, y: 1240, w: 64, h: 6, radius: 3, fill: i <= n ? (dark ? MINT : INK) : (dark ? WHITE : INK), ft: i <= n ? 0 : (dark ? 80 : 85) });
  if (n < 3) text(s, "DESLIZA →", { x: 760, y: 1226, w: 260, h: 34, size: 22, font: FM, color: dark ? MINT : INK, align: "right", valign: "middle", cs: 1.3 });
}
function title(s, a, b, accent, y, size) {
  s.addText([{ text: a + " ", options: { color: s._fg } }, { text: b, options: { color: accent } }],
    { x: px(60), y: px(y), w: px(960), h: px(size * 2.2), fontFace: F, bold: true, fontSize: pt(size), margin: 0, valign: "top", lineSpacingMultiple: 0.95, fit: "none" });
}

const R = A.rangos, rec = R.recencia, fr = R.frecuencia;
const cells = {}; A.cuadricula.flat().forEach((c) => (cells[c.key] = c));
const ret = A.retencion || {};
const tarjeta = A.tarjeta || {};

// ---------------- Lámina 1 ----------------
{
  const s = pres.addSlide(); s.background = { color: INK }; s._fg = WHITE;
  logo(s, "logo_blanco.png"); counter(s, 1, true);
  pill(s, "PROPUESTA · SEGMENTOS RFM", { x: 60, y: 150, w: 420, h: 48, color: WHITE, line: WHITE, lt: 82 });
  text(s, A.negocio, { x: 60, y: 218, w: 960, h: 44, size: 34, bold: true, color: WHITE, valign: "middle" });
  title(s, "Tu tarjeta ya sabe quién está", "por irse", MINT, 280, 72);
  text(s, "Boomerang acomoda solo a cada cliente en un grupo según dos preguntas:", { x: 60, y: 450, w: 960, h: 84, size: 30, color: MUTED, lh: 1.3 });
  [["R", "RECENCIA", "¿Hace cuánto vino?"], ["F", "FRECUENCIA", "¿Cuántas veces ha venido?"]].forEach(([l, n, q], i) => {
    const x = 60 + i * 492;
    box(s, { x, y: 560, w: 468, h: 230, radius: 30, fill: WHITE, ft: 92, line: WHITE, lt: 82 });
    text(s, l, { x: x + 28, y: 588, w: 100, h: 64, size: 64, bold: true, color: MINT });
    text(s, n, { x: x + 28, y: 666, w: 400, h: 26, size: 20, font: FM, color: MUTED, cs: 1.3 });
    text(s, q, { x: x + 28, y: 700, w: 412, h: 80, size: 32, bold: true, color: WHITE, lh: 1.1 });
  });
  text(s, "Cuando un cliente cambia de grupo, le llega un mensaje pensado para él. Sin que tú hagas nada.", { x: 60, y: 820, w: 960, h: 80, size: 28, color: MUTED, lh: 1.3 });
  text(s, "LO QUE VIMOS EN TU TARJETA", { x: 60, y: 930, w: 960, h: 28, size: 20, font: FM, color: MUTED, cs: 1.3 });
  const st = [];
  const lig = A.modo === "ligero";
  const nUrg = (A.urgentes || []).reduce((t, k) => t + (cells[k].clientes || 0), 0);
  if (lig) {
    st.push([String(A.clientes_rfm), "clientes en tus grupos RFM"]);
    st.push([String(nUrg), "clientes que hay que reactivar"]);
    st.push([String(A.tarjetas_instaladas), "tarjetas instaladas"]);
  } else if (ret.cohorte_14d_pct != null && ret.cohorte_14d >= 10) st.push([`${Math.round(ret.cohorte_14d_pct)}%`, "de tus clientes vuelve en menos de 2 semanas"]);
  else st.push([String(A.clientes_con_visita ?? "—"), "clientes ya usaron su tarjeta"]);
  const med = (A.regreso_dias || {}).mediana;
  if (lig) {} else if (med != null) { const m = Math.max(1, Math.round(med)); st.push([`${m} día${m !== 1 ? "s" : ""}`, "tardan en volver los que regresan"]); }
  else st.push([String(A.clientes_rfm ?? "—"), "clientes en tus grupos RFM"]);
  if (lig) {} else if (A.sin_estrenar) st.push([String(A.sin_estrenar), "tarjetas instaladas sin estrenar"]);
  else st.push([String(A.visitas ?? A.tarjetas_instaladas ?? "—"), A.visitas != null ? "visitas registradas con tarjeta" : "tarjetas instaladas"]);
  st.slice(0, 3).forEach(([big, sm], i) => {
    const x = 60 + i * 325;
    box(s, { x, y: 970, w: 309, h: 210, radius: 30, fill: WHITE, ft: 92, line: WHITE, lt: 82 });
    text(s, big, { x: x + 24, y: 994, w: 261, h: 56, size: 52, bold: true, color: WHITE });
    text(s, sm, { x: x + 24, y: 1062, w: 261, h: 100, size: 22, color: MINT, lh: 1.2 });
  });
  progress(s, 1, true);
}

// ---------------- Lámina 2 ----------------
{
  const s = pres.addSlide(); s.background = { color: CREAM }; s._fg = INK;
  pill(s, "TUS CLIENTES HOY", { x: 60, y: 80, w: 290, h: 48, color: INK, line: INK, lt: 85 });
  counter(s, 2, false);
  title(s, "Así quedan tus clientes", "en 9 grupos", FOREST, 160, 64);
  text(s, A.modo === "ligero" ? "Así están hoy tus clientes en Boomerang. En verde, los que hay que reactivar ya." : `Con los rangos que proponemos para ${A.negocio}. En verde, los que hay que reactivar ya.`, { x: 60, y: 310, w: 960, h: 80, size: 28, color: GREY, lh: 1.3 });
  const heads = ["1 VISITA", fr[1][1] > 2 ? `2–${fr[1][1]} VISITAS` : "2 VISITAS", `${fr[2][0]}+ VISITAS`];
  const cx = [256, 516, 776], cw = 244, labels = ["Recientes", "Enfriándose", "Por perderse"];
  heads.forEach((h, j) => text(s, h, { x: cx[j], y: 418, w: cw, h: 28, size: 20, font: FM, color: GREY, cs: 1.3 }));
  for (let i = 0; i < 3; i++) {
    const y = 462 + i * 186;
    if (A.modo === "ligero") text(s, labels[i], { x: 60, y: y + 66, w: 180, h: 36, size: 26, bold: true });
    else {
      text(s, `${rec[i][0]}–${rec[i][1]} días`, { x: 60, y: y + 50, w: 180, h: 36, size: 30, bold: true });
      text(s, labels[i], { x: 60, y: y + 92, w: 180, h: 30, size: 22, color: GREY });
    }
    for (let j = 0; j < 3; j++) {
      const c = cells[`r${i}f${j}`], hot = (A.urgentes || []).includes(c.key);
      box(s, { x: cx[j], y, w: cw, h: 170, radius: 30, fill: hot ? MINT : WHITE, line: hot ? null : INK, lt: 90 });
      text(s, String(c.clientes ?? "—"), { x: cx[j] + 24, y: y + 22, w: 200, h: 64, size: 64, bold: true });
      text(s, c.nombre, { x: cx[j] + 24, y: y + 96, w: 200, h: 60, size: 22, font: FM, color: hot ? DEEP : GREY, lh: 1.1, valign: "bottom" });
    }
  }
  const yb = 1030;
  if (A.sin_estrenar) {
    box(s, { x: 60, y: yb, w: 472, h: 120, radius: 30, fill: INK });
    text(s, String(A.sin_estrenar), { x: 88, y: yb, w: 120, h: 120, size: 52, bold: true, color: MINT, valign: "middle" });
    text(s, "instalaron la tarjeta y aún no la estrenan", { x: 210, y: yb, w: 300, h: 120, size: 22, color: WHITE, valign: "middle", lh: 1.2 });
  }
  box(s, { x: A.sin_estrenar ? 548 : 60, y: yb, w: A.sin_estrenar ? 472 : 960, h: 120, radius: 30, fill: WHITE, line: INK, lt: 90 });
  s.addText([{ text: `Después de ${R.inactivo_despues} días sin venir, el cliente pasa a `, options: { color: GREY } }, { text: "Inactivos", options: { color: INK, bold: true } }],
    { x: px((A.sin_estrenar ? 548 : 60) + 28), y: px(yb), w: px((A.sin_estrenar ? 472 : 960) - 56), h: px(120), fontFace: F, fontSize: pt(22), valign: "middle", margin: 0 });
  progress(s, 2, false);
}

// ---------------- Lámina 3 ----------------
{
  const s = pres.addSlide(); s.background = { color: WHITE }; s._fg = INK;
  logo(s, "logo_tinta.png"); counter(s, 3, false);
  title(s, "Lo que necesitamos", "que apruebes", FOREST, 156, 64);
  text(s, "Nosotros lo configuramos. Tu equipo solo escanea como siempre.", { x: 60, y: 318, w: 960, h: 40, size: 26, color: GREY });
  const env = C.envios || {}, aud = [];
  if (A.sin_estrenar && env.sin_estrenar) aud.push(`a las ${A.sin_estrenar} tarjetas sin estrenar`);
  const nEnf = ["r1f0", "r1f1", "r1f2", "r2f0", "r2f1", "r2f2"].reduce((t, k) => t + (cells[k].clientes || 0), 0);
  if (nEnf && env.enfriandose) aud.push(`a los ${nEnf} clientes que se están enfriando`);
  const nAut = Object.values(C.segmentos || {}).filter(Boolean).length + Object.values(C.extras || {}).filter(Boolean).length;
  const steps = [[`Ajustar los grupos a ${A.negocio}`, `${rec[0][0]}–${rec[0][1]}, ${rec[1][0]}–${rec[1][1]} y ${rec[2][0]}–${rec[2][1]} días · 1, 2–${fr[1][1]} y ${fr[2][0]}+ visitas`]];
  if (aud.length) { const t = aud.join(" y "); steps.push([`${aud.length} envío${aud.length > 1 ? "s únicos" : " único"}`, (t[0].toUpperCase() + t.slice(1) + (C.cuando ? `, ${C.cuando}` : "")).replace(/\.$/, "") + "."]); }
  steps.push([`Activar ${nAut} mensajes automáticos`, "Uno por grupo: cada cliente recibe el suyo al entrar"]);
  let y = 384;
  steps.forEach(([t, sub], k) => {
    box(s, { x: 60, y, w: 56, h: 56, radius: 28, fill: INK });
    text(s, String(k + 1), { x: 60, y, w: 56, h: 56, size: 26, bold: true, color: WHITE, align: "center", valign: "middle" });
    const tl = lines(t, 32, 880), sl = lines(sub, 24, 880, 0.52);
    text(s, t, { x: 140, y, w: 880, h: tl * 40, size: 32, bold: true });
    text(s, sub, { x: 140, y: y + tl * 40 + 4, w: 880, h: sl * 33, size: 24, color: GREY, lh: 1.15 });
    y += Math.max(56, tl * 40 + 4 + sl * 33) + 22;
  });
  const ds = (C.decisiones || []).filter((d) => d.pregunta).slice(0, 3);
  const urg = (A.urgentes || [])[0] || "r1f0";
  const ex = clean((C.segmentos || {})[urg]);
  if (ex && ds.length < 3) {
    const l = lines(`“${ex}”`, 28, 896, 0.52), h = 24 + 26 + 10 + l * 36 + 24;
    box(s, { x: 60, y: y + 6, w: 960, h, radius: 30, fill: INK });
    text(s, `EJEMPLO · ${cells[urg].nombre.toUpperCase()}`, { x: 92, y: y + 30, w: 896, h: 26, size: 20, font: FM, color: MUTED, cs: 1.3 });
    text(s, `“${ex}”`, { x: 92, y: y + 66, w: 896, h: l * 36, size: 28, color: WHITE, lh: 1.2 });
    y += h + 30;
  }
  if (ds.length) {
    text(s, ["UNA DECISIÓN TUYA", "DOS DECISIONES TUYAS", "TRES DECISIONES TUYAS"][ds.length - 1], { x: 60, y, w: 960, h: 26, size: 20, font: FM, color: GREY, cs: 1.3 });
    y += 40;
    ds.forEach((d) => {
      const l = lines(d.pregunta, 24, 640, 0.52), h = Math.max(80, l * 31 + 40);
      box(s, { x: 60, y, w: 960, h, radius: 30, fill: CREAM, line: INK, lt: 90 });
      text(s, d.pregunta, { x: 88, y, w: 640, h, size: 24, font: FM, valign: "middle", lh: 1.15 });
      pill(s, "SÍ", { x: 760, y: y + h / 2 - 24, w: 110, h: 48, size: 22, bold: true, color: INK, line: INK, lt: 70, cs: 0 });
      pill(s, "NO", { x: 886, y: y + h / 2 - 24, w: 110, h: 48, size: 22, bold: true, color: INK, line: INK, lt: 70, cs: 0 });
      y += h + 16;
    });
  }
  if (y > 1180) console.error(`aviso: la lámina 3 llega a y=${y}; revisa que no choque con el botón`);
  pill(s, "Responde con tu “sí” y lo dejamos funcionando", { x: 60, y: 1194, w: 960, h: 76, size: 28, bold: true, color: INK, fill: MINT, cs: 0 });
}

pres.writeFile({ fileName: OUT }).then((f) => console.log("ok", f));
