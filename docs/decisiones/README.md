# Registro de decisiones de arquitectura (ADR)

Cada decisión importante se documenta en un archivo numerado con el formato *Architecture Decision Record* (Michael Nygard): **contexto → decisión → alternativas → consecuencias**. Una decisión no se borra: si cambia, se crea un ADR nuevo que la reemplaza y la anterior se marca como *Reemplazada*.

| ADR | Título | Estado | Fecha |
|---|---|---|---|
| [001](ADR-001-postgresql-unico-motor.md) | PostgreSQL como único motor de base de datos | Aceptada | 2026-10-21 |
| [002](ADR-002-reglas-de-negocio-en-backend.md) | Semáforo y avance calculados en el backend | Aceptada | 2026-10-21 |
| [003](ADR-003-auditoria-con-usuario-de-sesion.md) | El autor de cada hito es el usuario de la sesión | Aceptada | 2026-10-21 |
| [004](ADR-004-usuario-bd-minimo-privilegio.md) | Usuario de base de datos propio con mínimo privilegio | Aceptada | 2026-10-21 |
| [005](ADR-005-jwt-en-cookie-httponly.md) | Sesión con JWT en cookie httpOnly | Aceptada (documentada a posteriori) | 2026-08-11 |
| [006](ADR-006-despliegue-costo-cero.md) | Despliegue de costo cero: Cloud Run + Neon PostgreSQL | Aceptada | 2026-10-21 |
| [007](ADR-007-estado-entregado.md) | Estado `ENTREGADO` como hito de cierre | Aceptada | 2026-10-21 |
