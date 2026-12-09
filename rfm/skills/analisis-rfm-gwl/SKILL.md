---
name: analisis-rfm-gwl
description: Analiza la cuenta de un cliente de GW Loyalty en Boomerangme (retención, transacciones raras, segmentos RFM), propone rangos y notificaciones por segmento, arma 3 láminas para el dueño y deja un plan listo para activar-automatizaciones-gwl.
---

# Análisis RFM + propuesta de automatizaciones (GW Loyalty)

Úsala cuando el CS pida revisar a un cliente para proponerle segmentos RFM y notificaciones. Responde en español de México. Las cifras salen solo de los datos de Boomerang o de lo que diga el CS; no inventes.

## Ahorro de tokens (IMPORTANTE)
No escribas ni reescribas código. Descarga los scripts y córrelos; no leas su contenido. No imprimas ni leas las operaciones: solo el resumen que imprime el script.

## 0. Lo que pide al CS (una sola pregunta, solo si falta)
1. Negocio (nombre como está en Boomerang).
2. Contexto en ≤5 líneas, todo opcional: giro y producto estrella · días/horarios fuertes o flojos · si acepta regalar algo y hasta dónde (sello de regalo, doble sello) · lo que ya platicó con el dueño o hay que evitar (temporadas, promos vigentes, palabras).
Si el CS no está o no contesta, sigue con lo que haya y dilo en "Supuestos".

## 1. Scripts (una vez por conversación)
```bash
mkdir -p ~/rfm && cd ~/rfm
B=https://raw.githubusercontent.com/luisreos-gwl/gwloyalty-reportes/main
for f in rfm/analyze_rfm.py rfm/build_canvas.py rfm/build_plan.py logo_blanco.png logo_tinta.png; do curl -sSO $B/$f; done
```
Si falla la descarga, avisa y detente; no reconstruyas el código.

## 2. Datos de Boomerang (MCP)
1. `search_companies` con el nombre → `id`, `phone` (teléfono del dueño, para excluir sus pruebas). Si hay varias coincidencias, pregunta cuál.
2. `impersonate_company` con ese id.
3. `list_templates`: elige la tarjeta activa principal (la de sellos, cashback o puntos; un cupón de bienvenida que se convierte en ella no es la principal) y anota su `id`. Si la respuesta se guardó en un archivo, esa ruta es `--tarjeta`. Si llegó en línea, escribe con Write `~/rfm/tarjeta.json` corto con lo que ves:
   `{"tipo":"stamp|cashback|reward|discount|coupon|membership|subscription","unidad":"sello|punto","recompensas":[{"umbral":2,"premio":"..."}],"niveles_cashback":[{"nombre":"Bronce","pct":3,"umbral":0}],"minimo":99,"pide_monto":false,"limite_sellos_dia":0,"happy_hours":0,"referidos":{"activo":true,"invita":1,"invitado":1},"resena":{"activo":false,"link":"","bono":0},"cumpleanos_bono":0,"cupon_bienvenida":""}`
   (`resena.activo` = la tarjeta tiene link de Google en `feedbackLinks`; `bono` = `welcomeBonuses.feedback`; `cumpleanos_bono` = `welcomeBonuses.birthday`; referidos = `referralProgram`.)
4. `list_operations` con `itemsPerPage: 100`, `startDate` = hoy − 120 días, página por página hasta cubrir `totalItems`. Las respuestas grandes se guardan solas en archivos: anota cada ruta. Si una página llega en línea (cuenta chica), guárdala tal cual con Write en `~/rfm/ops_pN.json`.
5. `stop_impersonation`.

## 3. Análisis
```bash
cd ~/rfm && python3 analyze_rfm.py --ops <rutas...> --out rfm_<slug>.json --negocio "<Negocio>" \
  --company-id <id> --template-id <tid> --tarjeta <archivo_de_la_tarjeta> --owner-phone <tel_dueño> [--exclude tel1,tel2]
```
Lee solo lo que imprime. Reglas para interpretarlo:
- **La mecánica manda**: `tarjeta` dice el tipo, la unidad (sello o punto), las recompensas por nivel o los % de cashback, el mínimo, y si hay referidos, reseñas y regalo de cumpleaños. Todo lo que escribas (mensajes, decisiones, láminas) habla de esa mecánica: sellos y premios en sellos; % y "te regresamos" en cashback; puntos en puntos; en cupón o membresía no se habla de acumular.
- **`sugerencias_config`**: ajustes de la tarjeta que vale la pena proponer al dueño (activar referidos, agregar link de reseñas, regalo de cumpleaños, pedir monto en el escáner, límite de sellos por día, happy hour). Van en la entrega al CS; las que necesitan un sí del dueño pueden ir como decisión en la lámina 3.
- **Retención que se presenta**: `cohorte_14d_pct` (de quienes llegaron hace ≥14 días, cuántos volvieron en ≤14 días). `total_pct` castiga a los recién llegados; úsalo solo como referencia interna.
- **Alertas** = candidatas, nunca afirmar fraude: ráfagas (misma tarjeta, varias visitas en ≤10 min), montos > 5× la mediana, sellos con compra bajo el mínimo, sellos múltiples en una operación. Si una ráfaga infla mucho a un cliente, vuelve a correr con `--exclude` y dilo.
- **Rangos**: el script los calcula (recencia por cuándo regresan los clientes; frecuencia por los niveles de recompensa). No los cambies salvo que el CS lo pida.
- `warnings` no vacío → dilo en el resumen (historial corto, pocos datos).

## 4. Mensajes (copy_<slug>.json)
Escribe con Write `~/rfm/copy_<slug>.json`, con este formato exacto:
```json
{"segmentos": {"r1f0": "...", "r2f0": "...", "r1f1": "...", "r2f1": "...", "r1f2": "...", "r2f2": "...", "inactivo": "..."},
 "extras": {"resena": "...", "referidos": "..."},
 "envios": {"sin_estrenar": "...", "enfriandose": "..."},
 "cuando": "lunes o martes a las 7:45 a.m.",
 "decisiones": [
  {"id": "regalo", "pregunta": "¿Regalamos 1 sello a los nuevos que están por perderse?", "celda": "r2f0", "cantidad": 1, "push_alterno": "..."},
  {"id": "happy_hour", "pregunta": "¿Doble sello los <día flojo>, el día más flojo?", "dia": "<día>", "multiplicador": 2, "push": "..."},
  {"id": "activar_referidos", "pregunta": "¿Activamos referidos: 1 sello para quien invita y 1 para su amigo?", "invita": 1, "invitado": 1},
  {"id": "agregar_resena", "pregunta": "¿Nos pasas tu link de Google para pedir reseñas?", "link": ""}]}
```
- Celdas: `r` = recencia (0 recientes, 1 enfriándose, 2 por perderse), `f` = frecuencia (0 una visita, 1 repetidores, 2 fans). **No escribas r0f0, r0f1 ni r0f2**: r0f0 ya recibe el aviso de progreso de la tarjeta, y r0f1/r0f2 los cubren los extras.
- r1/r2 = reactivar recordando lo más cercano que puede ganar con esa mecánica (el siguiente premio en sellos; su % o su saldo para usar en cashback/puntos; subir de nivel si hay niveles). inactivo = pretexto fuerte para volver.
- **Extras (siempre se escriben los dos):**
  - `resena`: pedir reseña en Google a quien acaba de volver (sale 2 h después de su visita). Si la tarjeta da bono por reseña, menciónalo con su cantidad. Que diga que el botón está en su tarjeta.
  - `referidos`: invitar a referir a los fans, con el premio real de cada lado ("ganan 1 sello cada uno", "20 puntos para ti y 30 para tu amigo").
  - Si la tarjeta no tiene link de Google o no tiene referidos, el mensaje se escribe igual: queda en espera hasta que el dueño diga sí a `agregar_resena` o `activar_referidos`.
- Tono (de la skill de notificaciones): tú, español de México, propio del giro y del producto estrella; ≤150 caracteres; 1 emoji distinto por mensaje; no hablar de vigencia ni de compra mínima; nombra recompensas reales (corrige dedazos y avísalo).
- `cuando`: ~15 min antes de la primera hora pico (`habitos.horas_pico`), en los días fuertes.
- `decisiones` (máximo 3, en este orden de prioridad):
  1. `activar_referidos` si referidos está apagado (o activo sin premio: misma decisión con los números que propones). Premio sugerido: 1 sello por lado; en cashback/puntos, algo cercano al 20–30% del ticket promedio.
  2. `agregar_resena` si no hay link de Google. Pide el link; no lo inventes.
  3. `regalo` si la celda r2f0 tiene clientes y el CS no dijo que no a incentivos: 1 sello, o en cashback/puntos una cantidad chica (≈10% del ticket promedio, redondeada).
  4. `happy_hour` si el día flojo tiene claramente menos visitas y la mecánica acumula (sellos, cashback, puntos): "doble sello" o "doble cashback".
  En cupón, membresía o prepago no propongas `regalo` ni `happy_hour`.

## 5. Láminas (lienzo de diseño)
1. `list_types` → slug del tipo Design. `create_from_type` con título "<Negocio> · Propuesta de segmentos RFM". Sus instrucciones llegan en la respuesta: los archivos que genera el script ya las cumplen; no reescribas el HTML.
2. `upload_asset` al nuevo lienzo con `logo_blanco.png` y `logo_tinta.png` → dos urls `/_blob/...`.
3. `python3 build_canvas.py rfm_<slug>.json copy_<slug>.json ~/rfm/canvas_<slug> <url_blanco> <url_tinta>`
4. `publish_files` (mode patch, una llamada a la vez, base_version de la anterior): primero `project/canvas.json` + `project/Main.dc.html`; luego `project/Segmentos.dc.html`; luego `project/Aprobacion.dc.html`.
5. `copy_file` desde el sistema de diseño DISEÑO GWL (slug 980ebd85-e51d-4709-821d-44226421f4a7): `project/tokens.json` → `project/ds/gwl/tokens.json`.
No hace falta revisar visualmente salvo que el CS lo pida.

## 6. Plan para la segunda skill
```bash
python3 build_plan.py rfm_<slug>.json copy_<slug>.json plan_rfm_<slug>.md <url_del_lienzo>
```
Guárdalo en el Proyecto si hay uno conectado (`project_write`, ruta `claude/rfm/plan_rfm_<slug>.md`, con `local_path`) y envíalo también al CS con SendUserFile. Es la única entrada que necesita `activar-automatizaciones-gwl`.

## 7. Entrega al CS (corto)
- Las láminas (la tarjeta del lienzo) y el plan.
- 4–6 líneas: retención (cohorte), en cuántos días regresan, grupos urgentes con conteo, tarjetas sin estrenar, alertas candidatas y `warnings`.
- Los mensajes por grupo en una tabla (grupo · clientes hoy · mensaje), incluidos los de reseña y referidos; marca los que esperan una decisión del dueño.
- Ajustes sugeridos a la tarjeta (`sugerencias_config`) en una lista corta, para platicarlos con el dueño aunque no vayan en las láminas.
- Mensaje de WhatsApp sugerido para el dueño: "Hola [Nombre] 👋 Te comparto la propuesta para reactivar a tus clientes con mensajes automáticos. Lo más importante: [frase clave]. Si te late, contéstame con tu sí y tus respuestas a las decisiones de la última lámina, y nosotros lo dejamos funcionando."
- Recordatorio: cuando el dueño apruebe, aplicar los rangos a mano en Boomerang (Ajustes → RFM) y luego correr `activar-automatizaciones-gwl` con el plan. Los rangos van primero; si se activan mensajes antes, al reacomodarse los grupos le llega mensaje a todos.
- Supuestos (si los hubo).

## Límites conocidos
- El nombre de los segmentos de Boomerang por celda (RfmNovice, etc.) es inferido; la segunda skill lo verifica con conteos antes de crear nada.
- No se sabe si Boomerang cuenta la frecuencia de toda la vida o solo dentro del rango de días; si es lo segundo, las columnas de 2+ visitas se llenan menos.
- Cuentas con miles de operaciones: limita `startDate` a 90 días si son más de ~15 páginas.
