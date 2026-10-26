# ADR-002 · Semáforo de entrega y porcentaje de avance calculados en el backend

- **Estado:** Aceptada
- **Fecha:** 2026-10-21

## Contexto
La regla que decide si una OC está *entregada*, *retrasada*, *en riesgo* o *en proceso*, y el cálculo del porcentaje de avance, estaban implementados tres veces en JavaScript (`admin.js`, `dashboard.js`, `tracking.js`). Las copias no coincidían: una OC recién creada aparecía con 17 % en el panel admin y 0 % en el cuadro general. Además, el código consideraba un estado `CANCELADO` que no existe en el backend.

## Decisión
La regla vive en una sola función de la capa de servicios, `backend/app/services/semaforo.py`, y la API devuelve los campos `semaforo` y `progreso`. El frontend solo traduce el código a texto e ícono (`SEMAFORO` en `frontend/js/api.js`).

## Consecuencias
- **A favor:** Las tres pantallas muestran siempre lo mismo.
- **A favor:** La regla tiene pruebas unitarias con fecha inyectada (`TestSemaforo`), que no dependen del día en que se ejecuten.
- **A favor:** Respeta la arquitectura por capas: la lógica de negocio no está en la vista.
- **En contra:** "Hoy" se calcula con la fecha del servidor. En Google Cloud el servidor corre en UTC, así que hay que fijar la zona horaria del negocio (`America/Bogota`) en la configuración (pendiente, ver el plan de trabajo).
