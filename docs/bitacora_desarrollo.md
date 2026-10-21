# Bitácora de desarrollo

Registro cronológico del trabajo sobre el proyecto: qué se hizo, por qué y cómo se verificó. Las entradas más recientes van primero. El detalle de cada decisión está en [`decisiones/`](decisiones/README.md).

---

## 2026-10-21 · Segunda auditoría, correcciones y paso a PostgreSQL

### Auditoría de arquitectura
- Revisión completa del backend (rutas, servicios, modelos, esquemas, seguridad) y del frontend (HTML y JavaScript).
- Calificación antes de corregir: **7.3 / 10**. El detalle está en la sección 7 de [`REVISION_ARQUITECTURA_EXPOSICION_SENA.md`](../REVISION_ARQUITECTURA_EXPOSICION_SENA.md).
- Cada sospecha se comprobó con una prueba antes de reportarla. Se encontraron 6 defectos que la suite existente no detectaba.

### Defectos corregidos (cada uno con su prueba de regresión)
| # | Defecto | Corrección |
|---|---|---|
| 1 | Crear `oc-001` con `OC-001` existente → error 500 | Se normaliza el número antes de comparar → 409 |
| 2 | Una fila duplicada en el Excel tumbaba toda la importación | Rollback solo de la fila fallida |
| 3 | Sin columna `proveedor_codigo`, el importador leía otra columna | Lectura segura por nombre de columna |
| 4 | El autor del historial lo enviaba el cliente (auditoría falsificable) | Se usa el usuario de la sesión ([ADR-003](decisiones/ADR-003-auditoria-con-usuario-de-sesion.md)) |
| 5 | El tracking público mostraba qué cuenta interna operó cada hito | Se omite ese dato en el endpoint público |
| 6 | *Open redirect* en el login | Solo se permite volver a páginas de la misma app |

### Mejoras de arquitectura
- Semáforo y porcentaje de avance movidos al backend ([ADR-002](decisiones/ADR-002-reglas-de-negocio-en-backend.md)).
- `lifespan` en lugar de `@app.on_event("startup")`, que está deprecado.
- Advertencia en el log si `SECRET_KEY` tiene el valor de fábrica.
- Tiempos de tránsito listados en el orden del flujo, no alfabéticamente.
- Redirección automática al login cuando expira la sesión.
- Menú móvil de `index.html` reparado (faltaba el JavaScript de Bootstrap).
- Resultado: `pytest` → **32/32** sin advertencias. Verificado en el navegador.
- Calificación después de corregir: **8.0 / 10**.

### Decisiones del autor (Fase 0 del plan)
- Agregar el estado `ENTREGADO`.
- Bootstrap, Bootstrap Icons y la fuente Inter como archivos locales.
- **PostgreSQL como único motor**, también en pruebas ([ADR-001](decisiones/ADR-001-postgresql-unico-motor.md)).
- Sustentación el **6 de diciembre de 2026**, por **Microsoft Teams**.
- Se creó un plan de trabajo hasta la sustentación (documento de seguimiento personal, fuera del repositorio).

### Limpieza del repositorio
- Eliminados `EVIDENCIA_GA6_AA2_EV02.md` y `.pdf`, `frontend/css.zip` y los mockups `frontend/mockup_inicio_mobile.html` y `mockup_tracking_mobile.html`. Siguen disponibles en el historial de Git.
- Las dos bases SQLite (`tracking_sena.db` de la raíz y de `backend/`) no estaban en Git, así que se movieron a `../_respaldo_sqlite/`, fuera del repositorio, en lugar de borrarlas.
- Se conservan `modelo_relacional_sena.md` y `.pdf` y `creacion_modelo_relacional_sena.md`; en la Fase 4 su contenido pasará a la documentación del proyecto.

### Entorno
- El entorno virtual `venv/` estaba roto: Python se había reinstalado en otra ruta. Se recreó con Python 3.12.10 y se reinstalaron las dependencias de `requirements.txt`.
- **Instalado PostgreSQL 18.6 + pgAdmin 4.** Se creó el rol `trackoc_app` y las bases `tracking_sena` y `tracking_sena_test` ([guía](entorno/instalacion_postgresql_windows.md), [ADR-004](decisiones/ADR-004-usuario-bd-minimo-privilegio.md)).
- `.env` apunta ahora a PostgreSQL con `trackoc_app`. Antes de modificarlo se dejó una copia en `.env.respaldo-2026-10-21`, también excluida de Git.
- Verificado: la aplicación crea las 8 tablas y las 7 llaves foráneas en PostgreSQL, y el flujo de login → crear OC → escanear → tracking público funciona.

### Google Cloud
- Creado el proyecto **`trackoc-sena`** ("TrackOC SENA"), con las etiquetas `proyecto=sena-adso` y `ambiente=produccion`.
- **Sin cuenta de facturación vinculada**, así que no puede generar costos. Vincularla es requisito de Google para usar la capa gratuita de Cloud Run; queda pendiente de la aprobación del autor (regla del proyecto: **costo 0**, todo lo que pueda generar costo se consulta antes).
- Capa gratuita verificada en la documentación oficial (2026-10-21): Cloud Run, 2 millones de solicitudes, 180.000 vCPU-segundos y 360.000 GiB-segundos al mes; Artifact Registry, 0,5 GB; Cloud Build, 2.500 minutos al mes; Secret Manager, 6 versiones activas. **Cloud SQL no tiene capa gratuita** (solo una prueba de 30 días), así que se descarta para la base de producción.

- Aprobado por el autor: arquitectura **Cloud Run + Neon** ([ADR-006](decisiones/ADR-006-despliegue-costo-cero.md)). Se descartó su idea de Firebase con la base en el PC, porque el servidor sería el portátil.
- Vinculada la cuenta de facturación **"Pago de Firebase"** (la que no usa el proyecto del dashboard), con presupuesto de COP 4.000 y alertas desde COP 40.
- Creados: repositorio de imágenes con limpieza automática, bucket regional de construcción con borrado a 1 día, secretos de producción y cuenta de servicio de solo lectura de secretos. Detalle en [`entorno/despliegue_google_cloud.md`](entorno/despliegue_google_cloud.md).
- Primera imagen construida en Cloud Build (46 s, 72 MB). Se verificó que no se subió ningún secreto.

### Preparación de la app para la nube
- `Dockerfile` multietapa con usuario sin privilegios; `.dockerignore` y `.gcloudignore`.
- Dependencias separadas: `requirements.txt` (producción) y `requirements-dev.txt` (pruebas).
- **Zona horaria del negocio** (`APP_TIMEZONE=America/Bogota`, función `hoy()` en `config.py`) para la fecha de las OC y el semáforo. Se comprobó la necesidad: a la misma hora, en París era 21 de octubre y en Bogotá todavía 20. Se agregó la dependencia `tzdata`.
- `/api/health` ahora verifica la conexión a la base y responde 503 si no contesta. `pytest` → **33/33**.

### Pruebas en PostgreSQL
- Commits del trabajo del día: 6 commits temáticos (limpieza, configuración, backend, frontend, contenedor, documentación).
- Las pruebas pasaron de SQLite en memoria a la base `tracking_sena_test` de PostgreSQL. La configuración compartida se movió a `backend/tests/conftest.py`: esquema creado una vez por sesión y `TRUNCATE … RESTART IDENTITY` antes de cada prueba.
- **Protección:** pytest se detiene si `TEST_DATABASE_URL` no termina en `_test` o coincide con la base de la aplicación. Verificado: al apuntarla a `tracking_sena`, no se ejecutó ninguna prueba.
- Verificado que las pruebas usan PostgreSQL de verdad: 1.162 transacciones registradas en `tracking_sena_test` durante una corrida. Resultado: **33/33**.
- Retirado de `database.py` el código específico de SQLite.

### Estado `ENTREGADO` (hito 7)
- Nuevo hito de cierre ([ADR-007](decisiones/ADR-007-estado-entregado.md)): `TRANSPORTE_FINAL` ahora significa "en última milla" (sigue en tránsito) y `ENTREGADO`, "recibida en tienda".
- Es una fila nueva del catálogo, sin cambios de esquema. `init.sql` actualizado y validado en una base temporal de PostgreSQL 18 (creada y borrada solo para la prueba).
- La siembra ahora completa los hitos faltantes y sincroniza nombre y descripción desde `config.py`. Verificado sobre la base de desarrollo existente (de 6 hitos): al arrancar se agregó `ENTREGADO` con 0 días, sin perder datos ni configuración.
- Al verificar en el navegador apareció un detalle: en el tracking público el hito final salía como "En curso". Corregido: con la OC entregada, todos los hitos se muestran completados.
- Frontend: botón de avanzar deshabilitado según el semáforo, séptimo color en el gráfico de estados y 7 hitos en una fila en la página de inicio.
- `pytest` → **38/38** (5 pruebas nuevas). Verificado en navegador: tracking público, panel admin y cuadro general.

### Hallazgos nuevos
- Windows está configurado en la zona horaria de París; PostgreSQL la heredó. Hay que fijar `America/Bogota` en la aplicación (pendiente).
- El proyecto se desplegará en **Google Cloud**. Implicaciones en el plan de trabajo.

---

## 2026-08-11 · Autenticación, seguridad y alineación de la base de datos
*(Reconstruido a partir del historial de Git y de la primera revisión de arquitectura.)*
- Sistema de usuarios: bcrypt + JWT en cookie httpOnly ([ADR-005](decisiones/ADR-005-jwt-en-cookie-httponly.md)).
- *Rate limiting* en el login, cambio de contraseña desde la interfaz, límites de tamaño y filas en la carga de Excel.
- Modelo `EstadoLogistico` con llaves foráneas reales; `init.sql` alineado con el esquema de SQLAlchemy.
- Repositorio conectado a GitHub.

## 2026-08-10 · Primera revisión de arquitectura
- Diagnóstico inicial: **5.3 / 10**.
- Corregidos: CORS, XSS, fecha fija en el semáforo, URL absoluta, manejo global de excepciones, entorno virtual y pruebas.
- Creación del repositorio Git y del `.gitignore`.
