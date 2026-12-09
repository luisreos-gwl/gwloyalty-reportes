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
3. `list_templates`: anota `id`, `type`, `mechanics.reward.stamps` (niveles, p. ej. "2,6,9"), recompensas (`reward.description`), mínimo de compra (`usageDescription` o términos) y si referidos está activo. Si hay varias tarjetas, usa la activa principal y dilo.
4. `list_operations` con `itemsPerPage: 100`, `startDate` = hoy − 120 días, página por página hasta cubrir `totalItems`. Las respuestas grandes se guardan solas en archivos: anota cada ruta. Si una página llega en línea (cuenta chica), guárdala tal cual con Write en `~/rfm/ops_pN.json`.
5. `stop_impersonation`.

## 3. Análisis
```bash
cd ~/rfm && python3 analyze_rfm.py --ops <rutas...> --out rfm_<slug>.json --negocio "<Negocio>" \
  --company-id <id> --template-id <tid> --tiers <niveles> --min <minimo> --owner-phone <tel_dueño> [--exclude tel1,tel2]
```
Lee solo lo que imprime. Reglas para interpretarlo:
- **Retención que se presenta**: `cohorte_14d_pct` (de quienes llegaron hace ≥14 días, cuántos volvieron en ≤14 días). `total_pct` castiga a los recién llegados; úsalo solo como referencia interna.
- **Alertas** = candidatas, nunca afirmar fraude: ráfagas (misma tarjeta, varias visitas en ≤10 min), montos > 5× la mediana, sellos con compra bajo el mínimo, sellos múltiples en una operación. Si una ráfaga infla mucho a un cliente, vuelve a correr con `--exclude` y dilo.
- **Rangos**: el script los calcula (recencia por cuándo regresan los clientes; frecuencia por los niveles de recompensa). No los cambies salvo que el CS lo pida.
- `warnings` no vacío → dilo en el resumen (historial corto, pocos datos).

## 4. Mensajes (copy_<slug>.json)
Escribe con Write `~/rfm/copy_<slug>.json`, con este formato exacto:
```json
{"segmentos": {"r1f0": "...", "r2f0": "...", "r1f1": "...", "r2f1": "...", "r1f2": "...", "r2f2": "...", "r0f1": "...", "r0f2": "...", "inactivo": "..."},
 "envios": {"sin_estrenar": "...", "enfriandose": "..."},
 "cuando": "lunes o martes a las 7:45 a.m.",
 "decisiones": [
  {"id": "regalo_sello", "pregunta": "¿Regalamos 1 sello a los nuevos que están por perderse?", "celda": "r2f0", "sellos": 1, "push_alterno": "..."},
  {"id": "happy_hour", "pregunta": "¿Doble sello los <día flojo>, el día más flojo?", "dia": "<día>", "multiplicador": 2, "push": "..."}]}
```
- Celdas: `r` = recencia (0 recientes, 1 enfriándose, 2 por perderse), `f` = frecuencia (0 una visita, 1 repetidores, 2 fans). **No escribas r0f0**: ya recibe el aviso de progreso de la tarjeta.
- r1/r2 = reactivar (recordar el premio más cercano según la columna); r0f1/r0f2 = agradecer e invitar a referir (solo si referidos está activo); inactivo = pretexto fuerte para volver.
- Tono (de la skill de notificaciones): tú, español de México, propio del giro y del producto estrella; ≤150 caracteres; 1 emoji distinto por mensaje; no hablar de vigencia ni de compra mínima; nombra recompensas reales (corrige dedazos y avísalo).
- `cuando`: ~15 min antes de la primera hora pico (`habitos.horas_pico`), en los días fuertes.
- `decisiones`: inclúyelas solo si el CS no dijo que no a incentivos. `regalo_sello` solo si la celda r2f0 tiene clientes; `happy_hour` solo si el día flojo tiene claramente menos visitas. Máximo 2.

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
- Los mensajes por grupo en una tabla (grupo · clientes hoy · mensaje).
- Mensaje de WhatsApp sugerido para el dueño: "Hola [Nombre] 👋 Te comparto la propuesta para reactivar a tus clientes con mensajes automáticos. Lo más importante: [frase clave]. Si te late, contéstame con tu sí y las dos decisiones de la última lámina, y nosotros lo dejamos funcionando."
- Recordatorio: cuando el dueño apruebe, aplicar los rangos a mano en Boomerang (Ajustes → RFM) y luego correr `activar-automatizaciones-gwl` con el plan. Los rangos van primero; si se activan mensajes antes, al reacomodarse los grupos le llega mensaje a todos.
- Supuestos (si los hubo).

## Límites conocidos
- El nombre de los segmentos de Boomerang por celda (RfmNovice, etc.) es inferido; la segunda skill lo verifica con conteos antes de crear nada.
- No se sabe si Boomerang cuenta la frecuencia de toda la vida o solo dentro del rango de días; si es lo segundo, las columnas de 2+ visitas se llenan menos.
- Cuentas con miles de operaciones: limita `startDate` a 90 días si son más de ~15 páginas.
