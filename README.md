# Reporte mensual GW Loyalty
Scripts que usa la skill `reporte-mensual-gw-loyalty`.
- `analyze.py <excel> <AAAA-MM> <pagado> "<Negocio>" [salida.json]` -> calcula las metricas.
- `build_report.js <salida.pptx> <metricas.json>` -> arma las 5 laminas (usa logo_blanco.png y logo_tinta.png de la misma carpeta).

# Análisis RFM (carpeta `rfm/`)
Scripts que usan las skills `analisis-rfm-gwl` y `activar-automatizaciones-gwl` (copia de las skills en `rfm/skills/`).
- `rfm/analyze_rfm.py --ops <archivos list_operations> --out rfm.json --negocio ... [--tiers 2,6,9 --min 99 --owner-phone ...]` -> retención, regreso, alertas, rangos RFM propuestos y cuadrícula.
- `rfm/analyze_rfm.py` acepta `--excel <export del Agency View>` (cuentas con historial largo) o `--segmentos <list_segments>` (modo ligero, sin transacciones).
- `rfm/build_pptx.js rfm.json copy.json Propuesta.pptx` -> 3 láminas 1080x1350 en PPTX con el estilo de los reportes (luego soffice -> PDF y pdftoppm -> PNG).
- `rfm/build_canvas.py` (versión anterior, para el lienzo de diseño; ya no la usa la skill).
- `rfm/build_plan.py rfm.json copy.json plan.md [url_laminas]` -> plan que lee la skill de activación.

Este repositorio es público: aquí solo va código. Nunca subas exports, JSON de clientes, planes ni reportes.

# Reporte mensual con ventana de 30 días
`python3 analyze.py export.xlsx <AAAA-MM-DD> <base> "<Negocio>" m.json`: el periodo son los 30 días anteriores a la fecha del reporte (el "Día del mes" del calendario de Conta). La base es el ingreso devengado estimado (columna O). Compara solo contra periodos de 30 días que el historial cubre completos: con 0 no hay comparación, con 1 no hay promedio, con 2 o 3 el promedio es de esos periodos. `AAAA-MM` sigue funcionando para el mes calendario.
