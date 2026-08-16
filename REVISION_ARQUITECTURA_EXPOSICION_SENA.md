# Revisión de Arquitectura — TrackOC Empresarial
### Preparación para exposición SENA — Etapa Lectiva

> **Cómo usar este documento:** cada punto tiene un checkbox `- [ ]`. A medida que se corrige, se marca `- [x]`. Las secciones están ordenadas por prioridad real de exposición, no por orden alfabético. Cada vez que se actualice la tabla de calificación por categoría (sección 0), se debe recalcular la **nota global** de abajo y agregar una fila al historial.

## 📊 Nota global actual: **8.7 / 10**

*Promedio simple de las 7 categorías evaluadas en la sección 0 (sin ponderar). Última actualización: 2026-08-11.*

| Rango | Veredicto |
|---|---|
| < 5.0 | No listo para exponer — hay bloqueantes técnicos evidentes |
| 5.0 – 6.9 | Aceptable con brechas que un jurado técnico notará |
| 7.0 – 8.4 | Listo con salvedades conocidas y ya documentadas |
| **8.5 – 10** | **← Aquí. Listo, pulido de nivel profesional** |

**Qué falta para el siguiente salto:** navegabilidad en 8 (falta paginación y quitar la dependencia de CDN) y arquitectura en 8 (sin Alembic, sin dockerizar). Seguridad ya está en 9 — lo único que le falta para el 10 es una pantalla de gestión de usuarios (hoy solo se puede cambiar la propia contraseña) y roles diferenciados. El proyecto ya está en el rango de "listo para exponer sin sorpresas"; lo que queda es pulido, no riesgo.

### Historial de calificación

| Fecha | Nota global | Motivo del cambio |
|---|---|---|
| 2026-08-10 (revisión inicial) | 5.3 / 10 | Diagnóstico crítico inicial: sin Git, CORS inseguro, bug de semáforo, sin manejo de errores, venv roto |
| 2026-08-10 (primera ronda de correcciones) | 7.4 / 10 | Corregidos: CORS, XSS, bug de fecha fija, URL hardcodeada, manejo global de excepciones, venv y tests reparados, Git inicializado, documentación actualizada |
| 2026-08-11 (sistema de autenticación) | 8.1 / 10 | Implementado login real: usuarios con contraseña hasheada (bcrypt), sesión JWT en cookie httpOnly, todas las rutas administrativas protegidas, tracking público preservado a propósito, probado en navegador y con pruebas automatizadas |
| 2026-08-11 (seguridad — segunda pasada) | 8.3 / 10 | Cerrados los tres pendientes de seguridad: *rate limiting* en el login (5 intentos / 15 min), cambio de contraseña desde la UI, límites de tamaño y filas en la carga de Excel. Probado con `pytest` y en servidor real |
| 2026-08-11 (alineación de base de datos) | 8.4 / 10 | `database/init.sql` y el esquema real ya coinciden: se agregó el modelo `EstadoLogistico` con FK real (cerrando la última "doble fuente de verdad") y la tabla `usuario` al script SQL. Se activó la aplicación de FK en SQLite (`PRAGMA foreign_keys=ON`) y se agregó una prueba que confirma que la restricción es real, no solo documental |
| 2026-08-11 (repositorio conectado a GitHub) | **8.7 / 10** | Se conectó y subió el repositorio a [github.com/SantiTovar/TRACKING-SENA](https://github.com/SantiTovar/TRACKING-SENA) (2 commits, working tree limpio, sin `.env`/`.db`/`venv/` en el historial). Cruza el umbral de "listo, pulido de nivel profesional" |

> **Decisiones de alcance:** la autenticación, que el 2026-08-10 se había dejado como limitación documentada por decisión del autor, se implementó el 2026-08-11 a pedido explícito ("Montemos un sistema de usuarios"), ese mismo día se completó con rate limiting, cambio de contraseña y límites de Excel ("ayúdame a terminar lo de seguridad"), se alineó la base de datos ("¿qué necesitas en la base de datos?" → alinear `init.sql`), y finalmente se conectó y subió el repositorio a GitHub ("súbelo todo"). Ver la explicación completa en la sección 6. Los archivos sueltos (`css.zip`, mockups móviles, `.db` duplicada), Alembic y el CRUD de usuarios siguen **fuera de alcance por decisión del autor**.

---

## 0. Resumen ejecutivo

El proyecto **TrackOC Empresarial** es una aplicación de trazabilidad logística (FastAPI + SQLAlchemy + PostgreSQL/SQLite + HTML/JS/Bootstrap) con arquitectura por capas (rutas → servicios → esquemas → modelos), 6 hitos logísticos secuenciales, historial auditable, dashboard con gráficos, carga masiva por Excel (con límites de tamaño/filas), **sistema de autenticación con JWT, rate limiting y cambio de contraseña**, y un esquema de base de datos **alineado entre `init.sql` y el código en ejecución** (FK reales, no solo documentadas), todo cubierto por una suite de pruebas automatizadas. La parte de **modelado de datos y normalización está muy bien documentada** (evidencias GA6-AA1-EV01 y GA6-AA2-EV02), probablemente el punto más fuerte para la evaluación.

Los hallazgos de la revisión inicial (CORS mal configurado, URL hardcodeada, bug del semáforo con fecha fija, XSS, ausencia de repositorio Git, `venv` roto, falta de autenticación, sin rate limiting, sin límites de carga, esquema desalineado) **ya fueron corregidos** — ver el detalle tachado en la sección 2 y la explicación del sistema de login en la sección 6. Lo que queda pendiente (paginación, dependencia de CDN, gestión de usuarios desde la UI, roles, Alembic) es pulido, no bloqueante.

Calificación honesta por categoría (sobre 10, como arquitecto crítico). Columna "inicial" = al momento de esta revisión; "actual" = después de las correcciones aplicadas hasta ahora:

| Categoría | Inicial | Actual | Comentario |
|---|---|---|---|
| Modelo de datos / normalización | 9 | 10 | Evidencia formal en 3 documentos, y ahora el esquema real coincide exactamente con lo documentado (FK reales, no solo en el papel) |
| Arquitectura de código (capas) | 8 | 8 | Separación clara routes/services/schemas/models; auth y el catálogo referencial se integraron sin romper el patrón |
| Seguridad | 2 | 9 | CORS, credenciales, XSS, autenticación real (bcrypt + JWT en cookie httpOnly), *rate limiting* en login, cambio de contraseña y límites de carga Excel. Falta gestión de usuarios desde la UI y roles |
| Navegabilidad / UX | 6 | 8 | Bug de semáforo y URL rota corregidos; flujo de login/logout probado en navegador. Falta paginación y dependencia de CDN |
| Robustez / manejo de errores | 5 | 8 | Manejo global de excepciones, logging, venv reparado, tests ya no dependen de Postgres, FK ahora se aplican de verdad en SQLite |
| Documentación | 7 | 9 | README y estructura actualizados, auditoría técnica documentada |
| Control de versiones | 0 | 9 | Repo Git con historial de 2 commits claros, subido a GitHub, `.env`/`.db`/`venv/` nunca expuestos |

---

## 1. Lo que el proyecto SÍ tiene (fortalezas) ✅

- [x] Arquitectura en capas clara: `routes/` → `services/` → `schemas/` → `models/`, sin lógica de negocio filtrada en los controladores.
- [x] Modelos SQLAlchemy 2.0 tipados (`Mapped[...]`) con relaciones bien definidas y cascadas correctas (`historial` se borra en cascada con la OC).
- [x] Modelo relacional normalizado hasta 3FN, con evidencia académica completa en [`creacion_modelo_relacional_sena.md`](creacion_modelo_relacional_sena.md), [`modelo_relacional_sena.md`](modelo_relacional_sena.md) y [`EVIDENCIA_GA6_AA2_EV02.md`](EVIDENCIA_GA6_AA2_EV02.md).
- [x] Soporte dual de base de datos (SQLite para pruebas/desarrollo, PostgreSQL para producción) vía SQLAlchemy.
- [x] Suite de pruebas automatizadas (`pytest`, `TestClient`, SQLite en memoria) cubriendo creación, transición de estados, timeline, escaneo, catálogos, dashboard y carga Excel.
- [x] Flujo de negocio real y bien modelado: 6 hitos logísticos secuenciales con historial auditable (`historial_tracking`).
- [x] Importador de Excel con plantilla descargable y reporte de errores fila por fila.
- [x] Dashboard con KPIs y 4 gráficos (Chart.js) más vista de línea de tiempo pública para tracking.
- [x] Migraciones ligeras automáticas al iniciar (`migrate.py`) que no destruyen datos existentes.
- [x] Documentación abundante y en español, acorde al nivel de la evidencia SENA.

---

## 2. Hallazgos críticos por categoría

### 2.1 Seguridad 🟢 (ver también la sección 6 para la explicación completa del login)

- [x] **Cero autenticación/autorización en toda la API y el panel admin.** Cualquiera con la URL podía crear/alterar OCs, tiendas, proveedores y configuración de tránsito. **Corregido el 2026-08-11**: se implementó un sistema de usuarios completo (bcrypt + JWT en cookie httpOnly). Todas las rutas administrativas ahora exigen `Depends(get_current_user)`; el tracking público sigue abierto a propósito. **Ver la explicación completa del diseño en la sección 6.**
- [x] **CORS mal configurado**: `allow_origins=["*"]` junto con `allow_credentials=True` — combinación insegura e inválida según la especificación fetch. **Corregido**: se cambió a `allow_credentials=False` en [`backend/app/main.py`](backend/app/main.py). Sigue siendo correcto tras agregar el login: la cookie de sesión funciona porque el frontend y la API son el mismo origen (`CORS` solo aplica a peticiones cross-origin, que esta app no hace).
- [x] **Credenciales en texto plano en `.env`** sin `.gitignore` que lo excluya. **Corregido**: se creó [`.gitignore`](.gitignore) que excluye `.env`, `*.db`, `venv/`, `__pycache__/` y `.pytest_cache/` antes de inicializar el repositorio Git, para que nunca queden en el historial.
- [x] **Carga de Excel sin límites reales**: solo se validaba la extensión del nombre de archivo, no había límite de tamaño ni de filas. **Corregido**: [`excel_import_service.py`](backend/app/services/excel_import_service.py) ahora rechaza archivos de más de 5 MB (`MAX_BYTES_EXCEL`) o con más de 5000 filas de datos (`MAX_FILAS_EXCEL`), con `HTTPException(400, ...)` antes de procesar el contenido.
- [x] **XSS almacenado potencial**: `admin.js`, `dashboard.js` y `tracking.js` insertaban datos con `innerHTML` sin escapar (`observaciones`, `tienda_nombre`, `tipo_mercancia`, etc.). **Corregido**: se agregó un helper `escapeHtml()` en [`api.js`](frontend/js/api.js) y se aplicó en todos los puntos donde se interpolan datos que vienen de la base de datos o del usuario, en los tres archivos.
- [x] Sin *rate limiting* en `/api/auth/login` — vulnerable a fuerza bruta sobre la contraseña del admin. **Corregido**: [`backend/app/rate_limit.py`](backend/app/rate_limit.py) bloquea con `429` tras 5 intentos fallidos en 15 minutos, contados por combinación IP + usuario (así un atacante no puede bloquear a otros usuarios probando su cuenta). Es en memoria (no Redis) — suficiente para un solo proceso; documentado como limitación si se despliega con varios workers.
- [x] `debug: bool = True` por defecto en `config.py` activaba el *echo* completo de SQL si no se sobreescribía por variable de entorno. **Corregido**: el valor por defecto ahora es `False` (seguro por defecto); `.env` puede seguir activándolo explícitamente en desarrollo.
- [x] Sin manejo global de excepciones — un error no controlado devolvía el stacktrace interno. **Corregido**: se agregó un `@app.exception_handler(Exception)` en [`main.py`](backend/app/main.py) que registra el error en el log del servidor y responde con un mensaje genérico.
- [x] **Contraseña de administrador por defecto** (`admin` / `cambiar123`, sembrada automáticamente): funcional para la demo, pero debía cambiarse antes de dejar la app accesible fuera de la máquina de exposición y no había forma de hacerlo desde la UI. **Corregido**: nueva pestaña "Cuenta" en `admin.html` + `POST /api/auth/cambiar-password`, verificado en navegador (login con la clave vieja falla, con la nueva funciona).

### 2.2 Base de datos 🟢

- [x] **Doble fuente de verdad del esquema**: [`database/init.sql`](database/init.sql) definía una tabla `estado_logistico` con FK real desde `orden_compra.estado_actual`, pero los modelos SQLAlchemy no creaban esa tabla — el catálogo de estados vivía solo como lista Python en `config.py`, y tampoco existía la tabla `usuario`. **Corregido (2026-08-11)**: se agregó el modelo `EstadoLogistico` ([`backend/app/models/estado_logistico.py`](backend/app/models/estado_logistico.py)), con FK real desde `orden_compra.estado_actual`, `historial_tracking.estado` y `config_transito.estado_codigo`, sembrado automáticamente desde `app.config.ESTADOS_LOGISTICOS` (que sigue siendo la fuente de verdad para orden/ícono/nombre). Se agregó también la tabla `usuario` a `init.sql`. Ambos lados — script SQL y esquema en ejecución — ya coinciden. Verificado con una prueba que confirma que la FK rechaza un código de estado inexistente (`TestIntegridadReferencialEstados`).
- [ ] **Sin herramienta de migraciones real** (Alembic). `migrate.py` ya no traga errores en silencio (ver sección 2.4), pero sigue siendo un mecanismo manual de `ALTER TABLE` sin versionado ni posibilidad de rollback.
- [ ] **Dos archivos SQLite duplicados** (`tracking_sena.db` en la raíz y en `backend/`) — confusión sobre cuál tiene los datos "reales" de la demo. *(Señalado, sin tocar — decisión del autor.)*
- [ ] Sin estrategia de backup/restore documentada.
- [ ] `Tienda.activa` / `Proveedor.activo` existen en el modelo pero no hay ningún endpoint para desactivarlos; `OrdenCompra` no tiene equivalente de soft-delete.

### 2.3 Navegabilidad y experiencia de usuario 🟡

- [x] **URL absoluta hardcodeada** `http://127.0.0.1:8000/...` en `dashboard.html` (enlace de descarga de plantilla Excel) — se rompía en cualquier despliegue que no fuera exactamente `localhost:8000`. **Corregido**: cambiada a ruta relativa `/api/dashboard/plantilla-excel`.
- [ ] Sin paginación en listados (`listar_ordenes`, tablas de tiendas/proveedores) — con datos de demo abundantes, las tablas crecen sin límite visual.
- [ ] Sin manejo de error consistente (no hay página 404 ni vista de error 500 amigable); los errores de `fetch` se muestran como alerta cruda con el mensaje técnico del backend.
- [ ] Archivos sueltos `mockup_inicio_mobile.html` y `mockup_tracking_mobile.html` en `frontend/`, no enlazados desde ninguna página — quedan como material muerto que puede generar la pregunta "¿esto se usa o no?" en la sustentación.
- [ ] Uso de `prompt()` nativo del navegador para pedir observaciones al avanzar una OC (`admin.js:258`) — funcional pero poco profesional para una demo formal.
- [ ] Semáforo de estado depende solo de emojis de color (🔴🟡🟢) sin texto accesible equivalente consistente.

### 2.4 Funcionamiento óptimo / bugs 🔴

- [x] **Bug de fecha fija**: `admin.js:214` **y también `tracking.js:134`** (no detectado en la primera pasada) usaban `new Date("2026-06-20T00:00:00")` como "hoy" para calcular el semáforo de retraso, mientras que `dashboard.js` sí usaba `new Date()` real. **Resultado: el semáforo del panel admin, el de tracking público y el del cuadro general no coincidían entre sí.** **Corregido** en ambos archivos.
- [ ] **Dependencia total de CDN externos** para Bootstrap CSS/JS, Bootstrap Icons y Google Fonts en `index.html`, `admin.html` y `tracking.html`. Si el día de la exposición no hay internet en la sala, **la interfaz pierde todo el estilo y los íconos**. `dashboard.html` además ni siquiera carga el JS de Bootstrap. *(Pendiente: requiere descargar los assets localmente — se hará con autorización explícita por ser una descarga de archivos externos.)*
- [x] `migrate.py` silenciaba cualquier excepción al alterar columnas sin dejar rastro. **Corregido**: ahora registra la excepción completa con `logger.exception(...)`.
- [x] Sin manejo global de excepciones (`@app.exception_handler`) — un error no controlado devolvía el stacktrace por defecto de Starlette si `debug` quedaba activo. **Corregido**, ver sección 2.1.
- [x] Sin logging estructurado — **corregido parcialmente**: se configuró `logging.basicConfig` en `main.py` (nivel según `settings.debug`) y se usa en el manejador global de excepciones y en las migraciones. Sigue faltando logging de negocio (quién hizo qué más allá del historial de OC).
- [x] **(Hallazgo nuevo, detectado al verificar los cambios) El `venv/` del proyecto estaba roto**: fue creado bajo el perfil de Windows `atovar` (`pyvenv.cfg` apuntaba a `C:\Users\atovar\...\Python313`) y la máquina actual usa el perfil `andre` — el intérprete base ya no existe, así que ni `pytest` ni `uvicorn` podían ejecutarse. **Corregido**: se recreó el entorno virtual con el Python del sistema (3.12) y se reinstalaron las dependencias de `requirements.txt`.
- [x] **(Hallazgo nuevo) El `README.md` afirmaba "las pruebas usan SQLite en memoria; no requieren PostgreSQL", pero era falso**: el evento `on_startup` de `main.py` importaba `engine`/`SessionLocal` directamente desde `app.database`, así que al correr los tests con `TestClient` igual intentaba crear tablas y sembrar datos contra el motor real configurado en `DATABASE_URL` (PostgreSQL) — los tests fallaban con `Connection refused` si no había un servidor Postgres corriendo. **Corregido**: `main.py` y `migrate.py` ahora referencian `database.engine`/`database.SessionLocal` de forma dinámica (vía el módulo, no el nombre importado), y el fixture de `test_tracking.py` usa `monkeypatch` para inyectar el motor SQLite de prueba antes de levantar la app. Verificado: `pytest` corre las 13 pruebas originales (hoy 17, tras sumar las de autenticación) sin ningún servicio externo.

### 2.5 Documentación y control de versiones 🟠

- [x] **No existía repositorio Git.** **Corregido**: se ejecutó `git init`, se creó un primer commit limpio y luego se conectó y subió a [github.com/SantiTovar/TRACKING-SENA](https://github.com/SantiTovar/TRACKING-SENA), excluyendo `venv/`, `.env`, `.db` y caches gracias al `.gitignore`.
- [x] Sin `.gitignore` — **corregido**, se creó antes de inicializar Git (excluye `venv/`, `__pycache__/`, `.pytest_cache/`, `*.db`, `.env`).
- [x] `ESTRUCTURA_PROYECTO.txt` estaba desactualizado. **Corregido**: se reescribió reflejando `dashboard.js`, `dashboard-dark.css`, los modelos/servicios de `agrupacion`, `config_transito`, `excel_import_service`, `transito_service`, y se referencian los documentos de evidencia.
- [x] `README.md` no documentaba el "Cuadro General" ni la carga masiva por Excel. **Corregido**: se amplió la tabla de rutas y endpoints, se agregaron notas visibles sobre la falta de autenticación y la dependencia de CDN, y una sección "Estado del proyecto y auditoría técnica" que enlaza a este documento.
- [ ] Archivo suelto `frontend/css.zip` (109 KB) sin propósito claro. *(Señalado, sin tocar — decisión del autor.)*
- [ ] Falta un manual de usuario / guion de demo pensado específicamente para el jurado — ver borrador en la sección 4 de este documento.

---

## 3. Plan de acción priorizado

### P0 — Bloqueantes antes de exponer (lo primero que se nota)

- [x] Corregir el bug de fecha fija del semáforo (en `admin.js` **y** `tracking.js`)
- [x] Corregir la URL absoluta hardcodeada en `dashboard.html`
- [x] Sanear la configuración CORS
- [x] Crear `.gitignore` (venv, `__pycache__`, `.pytest_cache`, `*.db`, `.env`)
- [ ] Decidir qué hacer con archivos sueltos: `css.zip`, mockups móviles, `.db` duplicada *(señalado, pendiente por decisión del autor)*
- [x] Autenticación real para el panel admin (implementada 2026-08-11, ver sección 6)
- [x] Inicializar repositorio Git con `.gitignore` y primer commit limpio

### P1 — Importantes (fortalecen la defensa técnica ante preguntas del jurado)

- [x] Autenticación para rutas de administración — implementada con JWT + cookie httpOnly + bcrypt (ver sección 6)
- [x] Sanitizar salidas HTML en frontend (`escapeHtml()` aplicado en `admin.js`, `dashboard.js`, `tracking.js`)
- [x] Alinear `database/init.sql` con el esquema real que genera SQLAlchemy — tabla `estado_logistico` con FK real y tabla `usuario` agregadas en ambos lados
- [x] Agregar manejo global de excepciones y un logging mínimo
- [x] Actualizar `README.md` y `ESTRUCTURA_PROYECTO.txt`
- [ ] Agregar paginación básica en listados grandes
- [ ] Vendorizar Bootstrap/Chart.js/Icons localmente para no depender de internet el día de la demo *(requiere descarga de archivos externos — pendiente de autorización explícita)*
- [x] Reparar el entorno virtual roto (`venv/` apuntaba a un perfil de Windows que ya no existe)
- [x] Corregir que la suite de pruebas dependiera silenciosamente de PostgreSQL pese a lo que decía el README

### P2 — Deseables (pulido, si sobra tiempo)

- [ ] Migrar a Alembic para versionado real de esquema
- [ ] Dockerizar (docker-compose con Postgres) para reproducibilidad
- [ ] Loading states / skeletons durante las peticiones
- [ ] Tests de casos límite adicionales (Excel con columnas faltantes, valores negativos, concurrencia)
- [ ] Manual de usuario ilustrado
- [x] Límite de tamaño/filas en la carga de Excel
- [x] *Rate limiting* en `/api/auth/login` (5 intentos / 15 min) — el de escaneo queda pendiente, es menos crítico al requerir sesión
- [ ] Pantalla de gestión de usuarios (crear/desactivar cuentas) — hoy existe cambio de la propia contraseña, pero no un CRUD completo de usuarios
- [ ] Roles diferenciados (admin vs. operador de bodega) sobre la base ya construida

---

## 4. Guion sugerido para la exposición

1. **Contexto y problema** (1 min): trazabilidad de OC desde proveedor hasta tienda física, 6 hitos logísticos.
2. **Modelo de datos** (2-3 min): mostrar el proceso de normalización (1FN→3FN) documentado en `creacion_modelo_relacional_sena.md`, apoyarse en el diagrama entidad-relación.
3. **Arquitectura del código** (2 min): explicar la separación en capas (`routes` → `services` → `schemas` → `models`) mostrando un flujo completo (por ejemplo, crear una OC) recorriendo los archivos.
4. **Seguridad / autenticación** (1-2 min): mostrar `login.html`, explicar en una frase el mecanismo (bcrypt + JWT en cookie httpOnly) apoyándote en el diagrama de la sección 6 — esto se adelanta a la pregunta que el jurado casi seguro va a hacer.
5. **Demo en vivo** (5 min), en este orden:
   - Entrar a `admin.html` sin sesión → mostrar que redirige solo a `login.html` (demuestra que la protección funciona)
   - Iniciar sesión → Cuadro General (dashboard con KPIs y gráficos)
   - Crear una orden de compra desde el panel admin
   - Registrar un "escaneo" y mostrar cómo avanza el estado
   - Cerrar sesión y consultar el tracking público por número de OC (línea de tiempo) — mostrar que **no** pide login, a propósito
   - Cargar un lote desde Excel usando la plantilla
6. **Pruebas automatizadas** (1 min): correr `pytest -v` en vivo (23 pruebas: estados, catálogos, dashboard, Excel, autenticación e integridad referencial) para mostrar que el flujo completo está probado.
7. **Cierre**: limitaciones conocidas que quedan (gestión de usuarios desde la UI, roles, Alembic) presentadas como *roadmap*, no como sorpresa si el jurado pregunta.

---

## 5. Checklist final pre-exposición

- [x] Repositorio Git creado localmente, con `.gitignore` y un primer commit limpio (56 archivos, sin `venv/`, `.env` ni `.db`)
- [x] Repositorio conectado a un remoto y subido: [github.com/SantiTovar/TRACKING-SENA](https://github.com/SantiTovar/TRACKING-SENA) (rama `master`, 2 commits, working tree limpio)
- [ ] Base de datos poblada con datos de demo creíbles y variados (varios estados, varias tiendas/proveedores)
- [x] Backend corriendo sin errores ni warnings bloqueantes al iniciar (verificado con `venv` reparado + SQLite)
- [x] Suite de pruebas automatizadas verificada: `pytest` → 23/23 pasando (login/logout/protección/rate limiting/FK), sin depender de PostgreSQL
- [x] Sistema de login probado de punta a punta en navegador real: redirección sin sesión, login correcto/incorrecto, logout, tracking público sigue accesible
- [ ] **Contraseña de administrador cambiada** si la app va a quedar accesible más allá de la máquina de exposición (por defecto `admin` / `cambiar123` en `.env`)
- [ ] Probado en una máquina/perfil de navegador limpio (sin caché ni sesión previa)
- [ ] **Plan B sin internet**: verificar si la sala de exposición tendrá wifi; si no, vendorizar Bootstrap/Fonts/Icons localmente (ver P1)
- [ ] Respuestas preparadas para preguntas previsibles del jurado: *"¿Cómo protegen las contraseñas?"*, *"¿Por qué JWT y no sesiones de servidor?"*, *"¿Por qué el tracking público no pide login?"*, *"¿Cómo migran el esquema en producción?"*, *"¿Por qué SQLite y Postgres a la vez?"*

---

## 6. Sistema de autenticación — explicación completa

> Implementado el 2026-08-11 a pedido explícito. Esta sección es material de estudio para la sustentación: si el jurado pregunta por seguridad, la respuesta está aquí.

### 6.1 Por qué este diseño

| Decisión | Alternativa descartada | Por qué |
|---|---|---|
| JWT firmado, guardado en cookie **httpOnly** | JWT en `localStorage` | Si hubiera un XSS (aunque ya está mitigado, ver 2.1), JavaScript no puede leer una cookie httpOnly. En `localStorage` sí podría robarlo con `document.localStorage`. |
| Cookie en vez de header `Authorization` manual | Adjuntar el token a mano en cada `fetch()` de `api.js` | El frontend y la API viven en el mismo origen (`FastAPI` sirve ambos con `StaticFiles`), así que el navegador manda la cookie solo automáticamente. Cero cambios en la lógica de `api.js`. |
| `bcrypt` para contraseñas | Guardar la contraseña o un hash simple (MD5/SHA) | `bcrypt` incluye *salt* automático y es deliberadamente lento — hace inviable el fuerza-bruta offline si alguien roba la base de datos. |
| Un solo rol ("usuario autenticado") | Roles admin/operador desde el día uno | Evita sobre-ingeniería: hoy no hay ninguna pantalla que distinga permisos. Se puede agregar `Usuario.rol` sobre esta base sin rehacer nada (queda en el roadmap P2). |
| Cookie `SameSite=Lax` | Sin protección CSRF | Un atacante en otro sitio no puede hacer que el navegador de la víctima mande la cookie en una petición cruzada de tipo `POST`/`PATCH`. No se necesitó un token CSRF aparte. |

### 6.2 Flujo de login (para explicar con el diagrama)

```mermaid
sequenceDiagram
    participant U as Usuario (navegador)
    participant F as Frontend (login.html)
    participant A as API /api/auth/login
    participant DB as Base de datos

    U->>F: Escribe usuario y contraseña
    F->>A: POST /api/auth/login {username, password}
    A->>DB: Busca Usuario por username
    DB-->>A: password_hash guardado
    A->>A: bcrypt.checkpw(password, password_hash)
    alt Credenciales válidas
        A->>A: Genera JWT firmado (username + expiración 8h)
        A-->>F: 200 OK + Set-Cookie: access_token (httpOnly, SameSite=Lax)
        F->>U: Redirige a dashboard.html
    else Credenciales inválidas
        A-->>F: 401 Unauthorized
        F->>U: Muestra "Usuario o contraseña incorrectos"
    end
```

En cada petición posterior a una ruta protegida, el navegador manda la cookie automáticamente; `get_current_user` (en `backend/app/security.py`) decodifica el JWT, valida la firma y la expiración, y busca el usuario activo en la base de datos. Si algo falla, responde `401` y el frontend redirige a `login.html`.

### 6.3 Piezas nuevas del proyecto

| Archivo | Rol |
|---|---|
| `backend/app/models/usuario.py` | Tabla `usuario`: `username`, `nombre_completo`, `password_hash`, `activo` |
| `backend/app/security.py` | `hash_password`, `verify_password`, `create_access_token`, `get_current_user` (dependencia FastAPI) |
| `backend/app/rate_limit.py` | Contador en memoria de intentos fallidos por IP+usuario, con ventana de 15 minutos |
| `backend/app/routes/auth_routes.py` | `POST /api/auth/login` (con rate limiting), `POST /api/auth/logout`, `GET /api/auth/me`, `POST /api/auth/cambiar-password` |
| `backend/app/seed.py` → `seed_admin_user` | Siembra el admin inicial desde `.env` si no existe ningún usuario |
| `frontend/login.html` + `frontend/js/login.js` | Formulario de acceso |
| `frontend/js/auth-guard.js` | Se carga en `admin.html`/`dashboard.html`; expone `window.AUTH_READY` — si no hay sesión, redirige antes de pedir datos |
| `admin.html` (pestaña "Cuenta") | Formulario para cambiar la propia contraseña |

### 6.4 Qué queda protegido vs. público (y por qué)

El tracking público (`GET /api/ordenes/numero/{oc}/timeline`, usado por `tracking.html`) se dejó **deliberadamente sin login** — es la funcionalidad que le permite a cualquiera con un número de OC consultar su pedido, como el tracking de una transportadora. Todo lo demás (crear/listar OCs, catálogos, dashboard, carga Excel, escaneo) exige sesión. El detalle completo está en la tabla de la sección "Diseño del sistema de autenticación" que se explicó al iniciar este trabajo, y en el propio código de `orden_routes.py`, `catalogo_routes.py` y `dashboard_routes.py`.

### 6.5 Cómo probarlo / demostrarlo

```bash
cd backend
pytest tests/test_tracking.py -v -k "Autenticacion or Password or RateLimit or LimitesExcel"
```

Verificado además en navegador real (ver historial de esta sesión): entrar a `admin.html` sin sesión redirige a `login.html`; login correcto lleva de vuelta a la página protegida con los datos cargados; el botón "Cerrar sesión" limpia la cookie; `tracking.html` sigue accesible sin sesión; cambiar la contraseña desde la pestaña "Cuenta" invalida la clave vieja y habilita la nueva; 6 intentos de login fallidos seguidos devuelven `429` en el sexto.

**Credenciales de la cuenta sembrada por defecto** (cámbialas desde la pestaña "Cuenta" del panel admin antes de exponer la app fuera de tu máquina): usuario y contraseña en `ADMIN_USERNAME` / `ADMIN_PASSWORD` dentro de `.env` (valores de fábrica: `admin` / `cambiar123`).

### 6.6 Rate limiting, cambio de contraseña y límites de Excel (segunda pasada, 2026-08-11)

A pedido explícito de cerrar los pendientes de seguridad, se completaron tres piezas más sobre la base del login:

- **Rate limiting en `/api/auth/login`**: `backend/app/rate_limit.py` lleva un contador en memoria por clave `"{ip}:{username}"`. Al quinto intento fallido en 15 minutos, el sexto (y siguientes, hasta que expire la ventana) responde `429 Too Many Requests` sin siquiera verificar la contraseña. Se usa la combinación IP+usuario (no solo IP) para que un atacante probando contra la cuenta de otra persona no bloquee accidentalmente a usuarios legítimos de la misma red. **Limitación aceptada**: es en memoria, así que con varios procesos/workers cada uno llevaría su propio conteo — suficiente para esta app de un solo proceso, documentado por si se despliega distinto.
- **Cambio de contraseña**: `POST /api/auth/cambiar-password` exige sesión activa y la contraseña actual correcta antes de aceptar la nueva (mínimo 8 caracteres). Nueva pestaña "Cuenta" en `admin.html` para hacerlo desde la UI, sin tocar la base de datos a mano.
- **Límites en la carga de Excel**: `excel_import_service.py` rechaza (con `400`) archivos de más de 5 MB o con más de 5000 filas de datos, antes de intentar procesarlos con `openpyxl` — evita que un archivo enorme cuelgue el proceso de importación.

### 6.7 Lo que NO incluye esta versión (a propósito)

- **Gestión de usuarios desde la UI**: hoy se puede cambiar la propia contraseña, pero crear, listar o desactivar cuentas todavía requiere insertar directamente en la base de datos (con `hash_password()` de `security.py`) o un script.
- **Roles/permisos diferenciados**: todo usuario autenticado puede hacer todo. No hay distinción admin vs. operador de bodega.
- **Recuperación de contraseña**: no existe flujo de "olvidé mi contraseña" (razonable: no hay envío de correos configurado en el proyecto).

Ninguno de estos bloquea la exposición — son extensiones naturales sobre una base ya sólida, y quedan documentadas en el plan P2 (sección 3) para que quede claro que es una decisión de alcance, no un descuido.
