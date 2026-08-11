# Revisión de Arquitectura — TrackOC Empresarial
### Preparación para exposición SENA — Etapa Lectiva

> **Cómo usar este documento:** cada punto tiene un checkbox `- [ ]`. A medida que se corrige, se marca `- [x]`. Las secciones están ordenadas por prioridad real de exposición, no por orden alfabético.

---

## 0. Resumen ejecutivo

El proyecto **TrackOC Empresarial** es una aplicación de trazabilidad logística (FastAPI + SQLAlchemy + PostgreSQL/SQLite + HTML/JS/Bootstrap) con arquitectura por capas (rutas → servicios → esquemas → modelos), 6 hitos logísticos secuenciales, historial auditable, dashboard con gráficos, carga masiva por Excel y una suite de pruebas automatizadas. La parte de **modelado de datos y normalización está muy bien documentada** (evidencias GA6-AA1-EV01 y GA6-AA2-EV02), probablemente el punto más fuerte para la evaluación.

El punto más débil, y el que más rápido detecta un jurado técnico, es que **el sistema no tiene ningún mecanismo de autenticación**: cualquier persona con la URL puede crear, alterar o borrar información desde el panel de administrador. A eso se suman inconsistencias de configuración (CORS, URLs hardcodeadas), un bug funcional visible (semáforo de retrasos con fecha fija) y la ausencia total de control de versiones (no hay repositorio Git).

Calificación honesta por categoría (sobre 10, como arquitecto crítico):

| Categoría | Nota | Comentario |
|---|---|---|
| Modelo de datos / normalización | 9 | Excelente, ya con evidencia formal en 3 documentos |
| Arquitectura de código (capas) | 8 | Separación clara routes/services/schemas/models |
| Seguridad | 2 | Sin autenticación, CORS mal configurado, credenciales en texto plano |
| Navegabilidad / UX | 6 | Funcional pero con bugs y dependencias externas frágiles |
| Robustez / manejo de errores | 5 | Migraciones silenciosas, sin manejo global de excepciones |
| Documentación | 7 | Fuerte en modelo de datos, débil en operación/despliegue |
| Control de versiones | 0 | No existe repositorio Git |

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

### 2.1 Seguridad 🔴 (lo primero que corregirá cualquier evaluador técnico)

- [ ] **Cero autenticación/autorización en toda la API y el panel admin.** Cualquiera con la URL puede crear/alterar OCs, tiendas, proveedores y configuración de tránsito (`backend/app/routes/*.py` — ningún endpoint tiene `Depends` de seguridad).
- [ ] **CORS mal configurado**: `allow_origins=["*"]` junto con `allow_credentials=True` ([`backend/app/main.py:36-42`](backend/app/main.py)) — combinación insegura y de hecho inválida según la especificación fetch (los navegadores la rechazan silenciosamente en escenarios con cookies).
- [ ] **Credenciales en texto plano en `.env`** (`postgresql://postgres:12345@...`) sin `.gitignore` que lo excluya. Si el repo se sube a GitHub para la evidencia, la contraseña queda expuesta en el historial para siempre.
- [ ] **Carga de Excel sin límites reales**: solo se valida la extensión del nombre de archivo ([`excel_import_service.py:66`](backend/app/services/excel_import_service.py)), no hay límite de tamaño máximo ni de filas — un archivo enorme puede colgar el proceso.
- [ ] **XSS almacenado potencial**: `admin.js`, `dashboard.js` y `tracking.js` insertan datos con `innerHTML` sin escapar (`observaciones`, `tienda_nombre`, `tipo_mercancia`, etc.). Un nombre de proveedor/tienda con `<img src=x onerror=...>` se ejecutaría al listarlo.
- [ ] Sin *rate limiting* en ningún endpoint (ni siquiera en el de escaneo, que es el más expuesto operativamente).
- [ ] `debug: bool = True` por defecto en [`config.py:18`](backend/app/config.py) activa el *echo* completo de SQL si no se sobreescribe explícitamente por variable de entorno — riesgo de fuga de datos en logs.

### 2.2 Base de datos 🟠

- [ ] **Doble fuente de verdad del esquema**: [`database/init.sql`](database/init.sql) define una tabla `estado_logistico` con FK real desde `orden_compra.estado_actual`, pero los modelos SQLAlchemy **no crean esa tabla** — el catálogo de estados vive solo como lista Python en `config.py`. El script SQL documentado no coincide con lo que la app genera realmente. Para la evidencia de modelado esto es coherente, pero para el código en ejecución es una inconsistencia que un evaluador puede detectar comparando ambos.
- [ ] **Sin herramienta de migraciones real** (Alembic). `migrate.py` hace `ALTER TABLE` envueltos en `try/except: pass` que traga cualquier error silenciosamente — si una migración falla, la app arranca igual en un esquema inconsistente sin dejar rastro.
- [ ] **Dos archivos SQLite duplicados** (`tracking_sena.db` en la raíz y en `backend/`) — confusión sobre cuál tiene los datos "reales" de la demo.
- [ ] Sin estrategia de backup/restore documentada.
- [ ] `Tienda.activa` / `Proveedor.activo` existen en el modelo pero no hay ningún endpoint para desactivarlos; `OrdenCompra` no tiene equivalente de soft-delete.

### 2.3 Navegabilidad y experiencia de usuario 🟡

- [ ] **URL absoluta hardcodeada** `http://127.0.0.1:8000/...` en [`dashboard.html:125`](frontend/dashboard.html) (enlace de descarga de plantilla Excel) — se rompe en cualquier despliegue que no sea exactamente `localhost:8000`.
- [ ] Sin paginación en listados (`listar_ordenes`, tablas de tiendas/proveedores) — con datos de demo abundantes, las tablas crecen sin límite visual.
- [ ] Sin manejo de error consistente (no hay página 404 ni vista de error 500 amigable); los errores de `fetch` se muestran como alerta cruda con el mensaje técnico del backend.
- [ ] Archivos sueltos `mockup_inicio_mobile.html` y `mockup_tracking_mobile.html` en `frontend/`, no enlazados desde ninguna página — quedan como material muerto que puede generar la pregunta "¿esto se usa o no?" en la sustentación.
- [ ] Uso de `prompt()` nativo del navegador para pedir observaciones al avanzar una OC (`admin.js:258`) — funcional pero poco profesional para una demo formal.
- [ ] Semáforo de estado depende solo de emojis de color (🔴🟡🟢) sin texto accesible equivalente consistente.

### 2.4 Funcionamiento óptimo / bugs 🔴

- [ ] **Bug de fecha fija**: [`admin.js:214`](frontend/js/admin.js) usa `new Date("2026-06-20T00:00:00")` como "hoy" para calcular el semáforo de retraso, mientras que [`dashboard.js:395`](frontend/js/dashboard.js) sí usa `new Date()` real. **Resultado: el semáforo del panel admin y el del cuadro general no coinciden entre sí**, y ambos mostrarán datos incorrectos después de esa fecha fija. Esto es visible con solo comparar las dos pantallas en vivo.
- [ ] **Dependencia total de CDN externos** para Bootstrap CSS/JS, Bootstrap Icons y Google Fonts en `index.html`, `admin.html` y `tracking.html`. Si el día de la exposición no hay internet en la sala, **la interfaz pierde todo el estilo y los íconos**. `dashboard.html` además ni siquiera carga el JS de Bootstrap.
- [ ] `migrate.py` silencia cualquier excepción al alterar columnas — sin logging, sin visibilidad de fallos.
- [ ] Sin manejo global de excepciones (`@app.exception_handler`) — un error no controlado devuelve el stacktrace por defecto de Starlette si `debug` queda activo.
- [ ] Sin logging estructurado de negocio (quién hizo qué, más allá del historial de OC).

### 2.5 Documentación y control de versiones 🟠

- [ ] **No existe repositorio Git inicializado.** Sin historial de commits no hay forma de mostrar evolución del trabajo, y es común que la evidencia SENA pida enlace a repositorio (GitHub/GitLab).
- [ ] Sin `.gitignore` — si se inicializa Git hoy tal cual, se subirían `venv/` (68 MB), `__pycache__/`, `.pytest_cache/`, los `.db` y el `.env` con credenciales.
- [ ] [`ESTRUCTURA_PROYECTO.txt`](ESTRUCTURA_PROYECTO.txt) desactualizado: no menciona `dashboard.js`, `dashboard-dark.css`, ni los modelos/servicios de `agrupacion`, `config_transito`, `excel_import_service`, `transito_service`.
- [ ] [`README.md`](README.md) no documenta el "Cuadro General" (`dashboard.html`) ni la carga masiva por Excel, ambas funcionalidades ya implementadas.
- [ ] Archivo suelto `frontend/css.zip` (109 KB) sin propósito claro — parece un respaldo olvidado.
- [ ] Falta un manual de usuario / guion de demo pensado específicamente para el jurado.

---

## 3. Plan de acción priorizado

### P0 — Bloqueantes antes de exponer (lo primero que se nota)

- [ ] Corregir el bug de fecha fija del semáforo en `admin.js`
- [ ] Corregir la URL absoluta hardcodeada en `dashboard.html`
- [ ] Sanear la configuración CORS (quitar `allow_credentials=True` si no se usan cookies, o restringir orígenes)
- [ ] Crear `.gitignore` (venv, `__pycache__`, `.pytest_cache`, `*.db`, `.env`)
- [ ] Decidir qué hacer con archivos sueltos: `css.zip`, mockups móviles, `.db` duplicada
- [ ] Documentar explícitamente la limitación de "sin autenticación" — o implementar un login mínimo para el panel admin

### P1 — Importantes (fortalecen la defensa técnica ante preguntas del jurado)

- [ ] Autenticación básica para rutas de administración (login + sesión, o API key simple)
- [ ] Sanitizar salidas HTML en frontend (evitar `innerHTML` directo con datos que vienen de la BD)
- [ ] Alinear `database/init.sql` con el esquema real que genera SQLAlchemy, o documentar la diferencia como decisión consciente
- [ ] Agregar manejo global de excepciones y un logging mínimo
- [ ] Actualizar `README.md` y `ESTRUCTURA_PROYECTO.txt`
- [ ] Agregar paginación básica en listados grandes
- [ ] Vendorizar Bootstrap/Chart.js/Icons localmente para no depender de internet el día de la demo

### P2 — Deseables (pulido, si sobra tiempo)

- [ ] Migrar a Alembic para versionado real de esquema
- [ ] Dockerizar (docker-compose con Postgres) para reproducibilidad
- [ ] Loading states / skeletons durante las peticiones
- [ ] Tests de casos límite adicionales (Excel con columnas faltantes, valores negativos, concurrencia)
- [ ] Manual de usuario ilustrado

---

## 4. Guion sugerido para la exposición

1. **Contexto y problema** (1 min): trazabilidad de OC desde proveedor hasta tienda física, 6 hitos logísticos.
2. **Modelo de datos** (2-3 min): mostrar el proceso de normalización (1FN→3FN) documentado en `creacion_modelo_relacional_sena.md`, apoyarse en el diagrama entidad-relación.
3. **Arquitectura del código** (2 min): explicar la separación en capas (`routes` → `services` → `schemas` → `models`) mostrando un flujo completo (por ejemplo, crear una OC) recorriendo los archivos.
4. **Demo en vivo** (5 min), en este orden:
   - Página de inicio → Cuadro General (dashboard con KPIs y gráficos)
   - Crear una orden de compra desde el panel admin
   - Registrar un "escaneo" y mostrar cómo avanza el estado
   - Consultar el tracking público por número de OC (línea de tiempo)
   - Cargar un lote desde Excel usando la plantilla
5. **Pruebas automatizadas** (1 min): correr `pytest -v` en vivo para mostrar que el flujo de estados está probado.
6. **Cierre**: limitaciones conocidas (autenticación pendiente) presentadas como *roadmap*, no como sorpresa si el jurado pregunta.

---

## 5. Checklist final pre-exposición

- [ ] Repositorio Git creado, con commits limpios y `README.md` actualizado
- [ ] Base de datos poblada con datos de demo creíbles y variados (varios estados, varias tiendas/proveedores)
- [ ] Backend corriendo sin errores ni warnings en consola al iniciar
- [ ] Probado en una máquina/perfil de navegador limpio (sin caché ni sesión previa)
- [ ] **Plan B sin internet**: verificar si la sala de exposición tendrá wifi; si no, vendorizar Bootstrap/Fonts/Icons localmente (ver P1)
- [ ] Respuestas preparadas para preguntas previsibles del jurado: *"¿Y la seguridad?"*, *"¿Por qué no hay login?"*, *"¿Cómo migran el esquema en producción?"*, *"¿Por qué SQLite y Postgres a la vez?"*
