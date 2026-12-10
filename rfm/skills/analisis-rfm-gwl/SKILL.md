---
name: analisis-rfm-gwl
description: Analiza un cliente de GW Loyalty en Boomerangme según su mecánica (retención, transacciones raras, RFM), propone rangos, mensajes, reseña y referidos, arma 3 láminas en PPTX y deja un plan para activarlo.
---

# Análisis RFM + propuesta de automatizaciones (GW Loyalty)

Úsala cuando el CS pida revisar a un cliente para proponerle segmentos RFM y notificaciones. Responde en español de México. Las cifras salen solo de los datos (Boomerang o el Excel) o de lo que diga el CS; no inventes.

## Ahorro de tokens (IMPORTANTE)
No escribas ni reescribas código. Descarga los scripts y córrelos; no leas su contenido. No imprimas ni leas las operaciones ni el Excel: solo el resumen que imprime el script.

## 0. Lo que pide al CS (una sola pregunta, solo si falta)
1. Negocio (nombre como está en Boomerang).
2. **Si la cuenta tiene más de ~2 meses: el Excel de transacciones del Agency View** (el mismo del reporte mensual). Bajar el historial por la API en cuentas grandes tarda 10+ minutos; el Excel tarda segundos.
3. Contexto en ≤5 líneas, todo opcional: giro y producto estrella · días/horarios fuertes o flojos · si acepta regalar algo y hasta dónde · lo que ya platicó con el dueño o hay que evitar.
Si el CS no está o no contesta, sigue con lo que haya y dilo en "Supuestos".

## 1. Scripts (una vez por conversación)
```bash
mkdir -p rfm && cd rfm
B=https://raw.githubusercontent.com/luisreos-gwl/gwloyalty-reportes/main
for f in rfm/analyze_rfm.py rfm/build_pptx.js rfm/build_plan.py logo_blanco.png logo_tinta.png; do curl -sSO $B/$f; done
```
Trabaja en una carpeta dentro del directorio de trabajo (no en ~), para poder enviar los archivos. Si falla la descarga, avisa y detente; no reconstruyas el código. Requiere pandas, openpyxl/xlrd y pptxgenjs (`NODE_PATH=$(npm root -g)`; si falta, instálalo).

## 2. Datos
1. `search_companies` con el nombre → `id`, `phone` (teléfono del dueño, para excluir sus pruebas). Si hay varias coincidencias, pregunta cuál.
2. `impersonate_company` con ese id.
3. `list_templates`: elige la tarjeta activa principal (sellos, cashback o puntos; un cupón de bienvenida que se convierte en ella no es la principal) y anota su `id`. Si la respuesta se guardó en un archivo, esa ruta es `--tarjeta`. Si llegó en línea, escribe con Write `rfm/tarjeta.json` corto:
   `{"tipo":"stamp|cashback|reward|discount|coupon|membership|subscription","unidad":"sello|punto","recompensas":[{"umbral":2,"premio":"..."}],"niveles_cashback":[{"nombre":"Bronce","pct":3,"umbral":0}],"minimo":99,"pide_monto":false,"limite_sellos_dia":0,"happy_hours":0,"referidos":{"activo":true,"invita":1,"invitado":1},"resena":{"activo":false,"link":"","bono":0},"cumpleanos_bono":0,"cupon_bienvenida":""}`
   (`resena.activo` = hay link de Google en `feedbackLinks`; `bono` = `welcomeBonuses.feedback`; `cumpleanos_bono` = `welcomeBonuses.birthday`; referidos = `referralProgram`.)
4. **Transacciones, según el caso:**
   - **Hay Excel** → úsalo (`--excel`) y no bajes operaciones.
   - **Sin Excel**: `list_operations` página 1 con `itemsPerPage: 100` y `startDate` = hoy − 120 días. Si `totalItems` ≤ 1,500, baja el resto en bloques de 6 páginas en paralelo (las respuestas grandes se guardan solas en archivos; anota cada ruta; si una página llega en línea, guárdala con Write en `rfm/ops_pN.json`; si una página da timeout, pídela otra vez). Si `totalItems` > 1,500: pide el Excel al CS; si no lo hay, usa el **modo ligero**: `list_segments` (guárdalo en `rfm/segmentos.json` si llega en línea) y avisa qué se pierde.
5. `stop_impersonation`.

## 3. Análisis
```bash
cd rfm && python3 analyze_rfm.py <--excel archivo.xlsx | --ops rutas... | --segmentos segmentos.json> --out rfm_<slug>.json \
  --negocio "<Negocio>" --company-id <id> --template-id <tid> --tarjeta <archivo_de_la_tarjeta> --owner-phone <tel_dueño> [--exclude tel1,tel2]
```
Lee solo lo que imprime. Reglas para interpretarlo:
- **La mecánica manda**: `tarjeta` dice el tipo, la unidad (sello o punto), las recompensas o los % de cashback, el mínimo, y si hay referidos, reseñas y regalo de cumpleaños. Todo lo que escribas habla de esa mecánica: sellos y premios en sellos; % y "te regresamos" en cashback; puntos en puntos; en cupón o membresía no se habla de acumular.
- **`sugerencias_config`**: ajustes de la tarjeta que vale la pena proponer al dueño. Van en la entrega al CS; las que necesitan un sí del dueño pueden ir como decisión en la lámina 3.
- **Retención que se presenta**: `cohorte_14d_pct` (de quienes llegaron hace ≥14 días, cuántos volvieron en ≤14 días). `total_pct` es referencia interna.
- **Alertas** = candidatas, nunca afirmar fraude: ráfagas (misma tarjeta o teléfono, varias visitas en ≤10 min), montos > 5× la mediana, sellos bajo el mínimo, sellos múltiples. Si una ráfaga infla mucho a un cliente, vuelve a correr con `--exclude` y dilo.
- **Rangos**: el script los calcula (recencia por cuándo regresan los clientes; frecuencia por los niveles de recompensa). En modo ligero son estándar (10/21/45 días) y los conteos son los de la configuración actual de la cuenta.
- **Cashback**: compara `puntos_ganados` contra `puntos_usados` y revisa `eventos` ("Point expired"): si casi no se usa, los mensajes giran en torno a usar el cashback.
- `warnings` no vacío → dilo en el resumen.

## 4. Mensajes (copy_<slug>.json)
Escribe con Write `rfm/copy_<slug>.json`, con este formato exacto:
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
- r1/r2 = reactivar recordando lo más cercano que puede ganar con esa mecánica (el siguiente premio en sellos; su cashback o saldo para usar; subir de nivel si hay niveles). inactivo = pretexto fuerte para volver.
- **Extras (siempre se escriben los dos):** `resena` pide reseña en Google a quien acaba de volver (sale 2 h después; si hay bono por reseña, menciónalo; el botón está en su tarjeta). `referidos` invita a referir a los fans con el premio real de cada lado. Si la tarjeta no tiene link de Google o referidos, el mensaje se escribe igual y queda en espera de la decisión del dueño.
- `envios.sin_estrenar` solo si hay tarjetas sin estrenar (no aplica en modo ligero).
- Tono (de la skill de notificaciones): tú, español de México, propio del giro y del producto estrella; ≤150 caracteres; 1 emoji distinto por mensaje; no hablar de vigencia ni de compra mínima; nombra recompensas reales (corrige dedazos y avísalo).
- `cuando`: ~15 min antes de la primera hora pico (`habitos.horas_pico`), en los días fuertes. En modo ligero, pregunta al CS o usa una hora razonable para el giro y dilo en Supuestos.
- `decisiones` (máximo 3, en este orden de prioridad):
  1. `activar_referidos` si referidos está apagado (o activo sin premio). Premio sugerido: 1 sello por lado; en cashback/puntos, ≈20–30% del ticket promedio.
  2. `agregar_resena` si no hay link de Google. Pide el link; no lo inventes.
  3. `regalo` si la celda r2f0 tiene clientes y el CS no dijo que no a incentivos: 1 sello, o en cashback/puntos ≈10% del ticket promedio, redondeado.
  4. `happy_hour` si el día flojo tiene claramente menos visitas y la mecánica acumula.
  En cupón, membresía o prepago no propongas `regalo` ni `happy_hour`.

## 5. Láminas (PPTX + PDF + PNG)
```bash
cd rfm && NODE_PATH=$(npm root -g) node build_pptx.js rfm_<slug>.json copy_<slug>.json "Propuesta_RFM_<slug>.pptx"
soffice --headless --convert-to pdf "Propuesta_RFM_<slug>.pptx"
pdftoppm -png -r 96 "Propuesta_RFM_<slug>.pdf" "lamina_<slug>"
```
Si `build_pptx.js` avisa que la lámina 3 se pasa, quita una decisión (la de menor prioridad) y vuelve a correr. Revisión visual: mira solo la lámina 3 (la más cargada) salvo que algo se vea raro. Usa el wrapper de soffice del entorno si el comando directo se cuelga.

## 6. Plan para la segunda skill
```bash
python3 build_plan.py rfm_<slug>.json copy_<slug>.json plan_rfm_<slug>.md
```
Guárdalo en el Proyecto si hay uno conectado (`project_write`, ruta `claude/rfm/plan_rfm_<slug>.md`, con `local_path`). Es la única entrada que necesita `activar-automatizaciones-gwl`.

## 7. Entrega al CS (corto)
- Con SendUserFile: el PPTX (editable en Canva), el PDF, los 3 PNG (para WhatsApp) y el plan.
- 4–6 líneas: retención (cohorte), en cuántos días regresan, grupos urgentes con conteo, tarjetas sin estrenar, uso del cashback si aplica, alertas candidatas y `warnings` (en modo ligero, di qué falta).
- Los mensajes por grupo en una tabla (grupo · clientes hoy · mensaje), incluidos reseña y referidos; marca los que esperan una decisión del dueño.
- Ajustes sugeridos a la tarjeta (`sugerencias_config`) en una lista corta.
- Mensaje de WhatsApp sugerido para el dueño: "Hola [Nombre] 👋 Te comparto la propuesta para reactivar a tus clientes con mensajes automáticos. Lo más importante: [frase clave]. Si te late, contéstame con tu sí y tus respuestas a las decisiones de la última lámina, y nosotros lo dejamos funcionando."
- Recordatorio: cuando el dueño apruebe, aplicar los rangos a mano en Boomerang (Ajustes → RFM) y luego correr `activar-automatizaciones-gwl` con el plan. Los rangos van primero; si se activan mensajes antes, al reacomodarse los grupos le llega mensaje a todos.
- Supuestos (si los hubo).

## Límites conocidos
- El nombre de los segmentos de Boomerang por celda (RfmNovice, etc.) es inferido; la segunda skill lo verifica con conteos antes de crear nada.
- No se sabe si Boomerang cuenta la frecuencia de toda la vida o solo dentro del rango de días; si es lo segundo, las columnas de 2+ visitas se llenan menos.
- El Excel se lee con la hora tal cual viene (se toma como hora local del negocio). Si no trae columna de tarjeta, las alertas de ráfaga se buscan por teléfono.
- En modo ligero no hay retención, días de regreso, alertas, horas pico ni tarjetas sin estrenar, y los conteos cambian al aplicar los rangos nuevos.
