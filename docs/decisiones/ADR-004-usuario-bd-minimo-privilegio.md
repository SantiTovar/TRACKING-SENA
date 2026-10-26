# ADR-004 · Usuario de base de datos propio con mínimo privilegio

- **Estado:** Aceptada
- **Fecha:** 2026-10-21

## Contexto
La configuración inicial conectaba la aplicación con el superusuario `postgres`. Si la aplicación tuviera una vulnerabilidad (por ejemplo, inyección SQL), un atacante tendría control total del servidor de base de datos, incluidas otras bases.

## Decisión
La aplicación se conecta con el rol `trackoc_app`, que:
- solo tiene permiso de inicio de sesión (`LOGIN`) a nivel de servidor: no es superusuario y no crea bases ni roles;
- es **dueño** únicamente de `tracking_sena` y `tracking_sena_test`.

El superusuario `postgres` queda reservado para tareas de administración: instalación, respaldos y creación de roles.

## Consecuencias
- **A favor:** Aplica el principio de mínimo privilegio (OWASP).
- **A favor:** Es el mismo modelo que se usará en Cloud SQL, con un usuario de aplicación distinto del administrador.
- **Nota:** Las contraseñas de ambos roles se generaron aleatoriamente y se guardan fuera del repositorio (ver la guía de instalación).
