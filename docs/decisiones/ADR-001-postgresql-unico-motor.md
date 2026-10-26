# ADR-001 · PostgreSQL como único motor de base de datos

- **Estado:** Aceptada
- **Fecha:** 2026-10-21

## Contexto
La aplicación soportaba dos motores: SQLite (pruebas y desarrollo rápido) y PostgreSQL (producción). Las pruebas automatizadas corrían solo sobre SQLite. Entre ambos motores hay diferencias reales: fechas con zona horaria, llaves foráneas desactivadas por defecto en SQLite, comportamiento de `LIKE` con mayúsculas y concurrencia. Por eso una prueba que pasa en SQLite no garantiza el mismo resultado en PostgreSQL. El proyecto se sustentará sobre PostgreSQL y se desplegará en Google Cloud.

## Decisión
Usar **PostgreSQL en todos los ambientes**: desarrollo, pruebas automatizadas y producción.
- Desarrollo: base `tracking_sena` en PostgreSQL 18 local.
- Pruebas: base separada `tracking_sena_test`, para que las pruebas nunca toquen los datos de la demo.
- Producción: PostgreSQL administrado (Cloud SQL).

## Alternativas consideradas
| Alternativa | Por qué se descartó |
|---|---|
| Mantener SQLite en las pruebas | Rompe la paridad entre ambientes y puede esconder errores que solo aparecen en producción |
| SQLite en todos los ambientes | No es adecuado para concurrencia ni para un despliegue en la nube |

## Consecuencias
- **A favor:** Paridad entre desarrollo y producción (principio *dev/prod parity* de *The Twelve-Factor App*).
- **A favor:** Las restricciones de integridad (FK, UNIQUE) se prueban en el mismo motor que las aplica en producción.
- **En contra:** Desarrollar y probar requiere PostgreSQL instalado (ver [`../entorno/instalacion_postgresql_windows.md`](../entorno/instalacion_postgresql_windows.md)).
- **En contra:** El esquema se debe versionar con migraciones (Alembic), no con `create_all`.
- **A favor:** Implementado el 2026-10-21: se retiró el código específico de SQLite y las pruebas corren contra `tracking_sena_test` (`backend/tests/conftest.py`), con una verificación que impide ejecutarlas sobre la base de la aplicación.
