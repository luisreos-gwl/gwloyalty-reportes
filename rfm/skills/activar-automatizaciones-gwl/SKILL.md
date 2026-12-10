---
name: activar-automatizaciones-gwl
description: Deja armadas y activas en Boomerangme las notificaciones por segmento RFM y los envíos únicos que el dueño aprobó, a partir del plan_rfm que genera analisis-rfm-gwl.
---

# Activar automatizaciones RFM (GW Loyalty)

Úsala cuando el dueño ya aprobó la propuesta de `analisis-rfm-gwl`. Responde en español de México. Todo lo que se activa aquí manda mensajes reales a clientes y no se puede deshacer: nada sale sin el "sí" del CS en el chat.

## Entrada
El archivo `plan_rfm_<slug>.md` (adjunto, pegado o en el Proyecto en `claude/rfm/`; si no lo dan, búscalo ahí con `project_search`). Usa solo el bloque JSON del final.

## 1. Confirmar con el CS (una sola pregunta, con las 3 cosas)
1. ¿El dueño aprobó? 2. Respuesta a cada decisión del plan (sí/no; para `agregar_resena`, el link de Google). 3. ¿Ya aplicaste los rangos en Boomerang (Ajustes → RFM)? Si no, dale los rangos del plan y detente hasta que confirme: con los rangos viejos los grupos son otros.
Pide también fecha para los envíos únicos si el plan solo dice "lunes o martes".

## 2. Verificar la cuenta
1. `impersonate_company` con `company_id` y `whoami` (el nombre debe coincidir con `negocio`).
2. `list_segments`. Si el plan dice `"modo": "ligero"`, sus conteos son de la configuración vieja: no compares celda por celda; solo confirma que existan los `rfmSegmentName` del plan y que el total de los 9 grupos se parezca al del plan, y avisa al CS que el mapeo no se pudo verificar por conteos. Si no, compara el `customersCount` de cada `rfmSegmentName` del plan con `conteo_esperado`. Pasaron días desde el análisis, así que acepta diferencias chicas (±max(3, 25%)). El total de los 9 grupos debe parecerse al total esperado.
   - Si el total no cuadra → los rangos no están aplicados o son otros: detente y díselo al CS.
   - Si el total cuadra pero dos celdas parecen intercambiadas, el mapeo inferido está mal en esas celdas: muéstralo y pide al CS que confirme en Ajustes → RFM qué nombre ve en cada lugar. No crees esas automatizaciones hasta tenerlo.
3. `list_workflows`: si ya hay workflows "RFM · …" de este plan, no los dupliques; pregunta si se reemplazan.

## 3. Mostrar lo que se va a crear y pedir el sí
Lista corta: cada automatización (grupo, mensaje, sellos de regalo si aplica), cada envío único (audiencia, cuántos, fecha y hora) y el happy hour si aplica. Termina con una pregunta aparte, por ejemplo: "¿Creo y activo estas 8 automatizaciones y programo los 2 envíos para el martes 15 a las 7:45 a.m.?" Sin un sí claro, no sigas.

## 4. Crear
Nombre de cada workflow: `RFM · <grupo>` o `RFM · Envío · <nombre>`. Ningún create es idempotente: antes de reintentar algo, revisa `list_workflows`.
1. **Automatización por grupo** (`create_workflow`, primero con `activate: false`):
   `{"startTransitionRefId":"push","event":{"trigger":"becomeRfmSegment","parameters":{"rfmSegmentName":"<rfmSegmentName>"}},"transitions":[{"refId":"push","action":"sendPush","parameters":{"message":"<push>"}}]}`
   Si `regalo` = sí y la celda coincide: empieza en `{"refId":"regalo","action":"accrual","parameters":{"templateId":<template_id>,"accrualUnit":"<accrualUnit del plan: stamp o point>","accrualCount":<cantidad>},"next":"push"}` (startTransitionRefId "regalo") y usa `push_alterno` como mensaje.
   Si la automatización trae `retraso_min` (reseña y referidos): empieza en `{"refId":"espera","action":"delay","parameters":{"delayMinutes":<retraso_min>},"next":"push"}` (startTransitionRefId "espera").
   Si trae `requiere` y `listo` es false: créala solo si el dueño dijo sí a `agregar_resena` / `activar_referidos` y ese ajuste ya quedó hecho (paso 4.5); si no, déjala fuera y dilo.
   Haz el primero solo y revisa la respuesta: si rechaza `rfmSegmentName`, no adivines formatos; reporta el error exacto y detente. Si pasa, crea los demás.
2. **Envío único a tarjetas sin estrenar**: `send_push` con `audience: "single_card"`, `cardId` y `scheduledAt` (con offset, p. ej. `2026-12-15T07:45:00-06:00`) por cada tarjeta del plan. No es idempotente: lleva la cuenta de las que ya salieron.
3. **Envío único a segmentos**: `create_workflow` con trigger `scheduledTime`, `parameters: {"segmentIds":[ids de list_segments para rfmSegmentNames], "runAt":"<fecha y hora local>", "timezone":"America/Mexico_City"}` y una transición `sendPush`. La hora debe ser futura (si ya pasó, sale en un minuto).
4. **Happy hour** (si = sí): `get_template` y mira `mechanics.happyHours`. Si ya hay entradas, sigue su mismo formato; si está vacío, no adivines el formato: pide al CS configurarlo en el panel de Boomerang (la tarjeta → happy hours, día y multiplicador del plan) y, cuando confirme, programa el `push` del plan con `send_push` `all_cards` para el próximo día indicado antes de la hora pico.
5. **Ajustes de tarjeta aprobados** (antes de crear las automatizaciones que los requieren). Primero `get_template` y guarda lo que hay.
   - `activar_referidos` = sí: `update_template` con `settings: {"referralProgram": {"enabled": true, "referrer": {"<stamps|points>": <invita>}, "referral": {"<stamps|points>": <invitado>}}}` (stamps en tarjeta de sellos, points en las demás).
   - `agregar_resena` = sí y el CS dio el link: `feedbackLinks` reemplaza la lista completa, así que manda todas las que ya existen con su `id` tal cual y agrega `{"service": "google", "link": "<link>", "autoRedirect": true}`. Si no hay link, no lo inventes: deja pendiente la automatización de reseña.
   - Después, `get_template` otra vez y confirma que quedó como esperabas.
6. Activa cada workflow de automatización con `activate_workflow` solo después de crearlos todos sin error. Los de envío único se activan al crearlos o con `activate_workflow`.

## 5. Cerrar
1. `list_workflows` y confirma que estén `active`; `stop_impersonation`.
2. Actualiza el plan: marca las casillas de Estado, cambia las decisiones a sí/no y agrega al final una sección "Creado" con nombre, id y estado de cada workflow y las fechas de envío. Guárdalo en la misma ruta del Proyecto (`project_write`).
3. Al CS, en 3–5 líneas: qué quedó activo, cuándo salen los envíos y qué revisar en una semana (cuántos clientes regresaron de los grupos urgentes; correr de nuevo `analisis-rfm-gwl` en 4–6 semanas).

## Nunca
- Activar algo sin el sí del CS en este chat, aunque el plan diga "si" en una decisión.
- Cambiar rangos RFM, recompensas o la tarjeta, salvo los ajustes aprobados de referidos, link de reseñas y happy hour con formato conocido.
- Reintentar un envío sin revisar antes si ya salió.
