# ADR-005 · Sesión con JWT en cookie httpOnly

- **Estado:** Aceptada (documentada a posteriori; implementada el 2026-08-11)
- **Fecha:** 2026-08-11

## Contexto
El panel de administración y el cuadro general no tenían autenticación. Se necesitaba un mecanismo de sesión simple para una aplicación en la que el frontend y la API se sirven desde el mismo origen (FastAPI con `StaticFiles`).

## Decisión
- Contraseñas guardadas con **bcrypt** (sal automática y costo deliberadamente alto).
- Al iniciar sesión, la API emite un **JWT firmado (HS256)** con el usuario y la expiración (8 h), y lo guarda en una cookie **httpOnly** con `SameSite=Lax`.
- Las rutas protegidas usan la dependencia `get_current_user`.
- *Rate limiting* en el login: 5 intentos fallidos por IP y usuario en 15 minutos.

## Alternativas consideradas
| Alternativa | Por qué se descartó |
|---|---|
| JWT en `localStorage` | Un ataque XSS podría leerlo; una cookie httpOnly no es accesible desde JavaScript |
| Sesiones guardadas en el servidor | Requieren un almacenamiento compartido (Redis o una tabla) para escalar a varias instancias |

## Consecuencias
- **A favor:** Sin estado en el servidor: escala horizontalmente (varias instancias en Cloud Run).
- **En contra:** Un token sigue siendo válido hasta que expira, aunque se cierre sesión o se cambie la contraseña. Mitigación planificada: campo `token_version` en `usuario`.
- **En contra:** El *rate limiting* está en memoria: con varias instancias, cada una lleva su propio conteo. En la nube conviene moverlo a la base de datos o a Redis.
- **En contra:** En producción con HTTPS, `COOKIE_SECURE` debe estar en `true`.
