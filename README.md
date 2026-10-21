# Tracking Logístico OC Empresariales

Aplicación web para trazabilidad de órdenes de compra desde el proveedor hasta la tienda física destino.

## Stack

| Capa | Tecnología |
|------|------------|
| Backend | Python 3.11+ / FastAPI |
| Frontend | HTML5, CSS3, Bootstrap 5, Vanilla JS |
| Base de datos | PostgreSQL + SQLAlchemy |
| Tests | pytest + httpx |

## Documentación

Índice completo en [`docs/README.md`](docs/README.md): bitácora, decisiones de arquitectura (ADR) y guías de entorno.

## Estructura del proyecto

Ver archivo `ESTRUCTURA_PROYECTO.txt` para el árbol completo de directorios.

## Requisitos previos

- Python 3.11 o superior
- PostgreSQL 18 (ver [`docs/entorno/instalacion_postgresql_windows.md`](docs/entorno/instalacion_postgresql_windows.md))

## Instalación

```bash
# 1. Crear entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Instalar dependencias
pip install -r requirements-dev.txt   # producción + herramientas de prueba

# 3. Configurar variables de entorno
copy .env.example .env
# Editar DATABASE_URL con credenciales reales.
# El archivo .env NUNCA debe subirse al repositorio (ya está en .gitignore).

# 4. Crear base de datos y ejecutar script SQL
psql -U postgres -c "CREATE DATABASE tracking_sena;"
psql -U postgres -d tracking_sena -f database/init.sql
```

## Ejecución

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Abrir en el navegador: **http://localhost:8000**

- `/` — Página de inicio (pública)
- `/login.html` — Inicio de sesión
- `/dashboard.html` — Cuadro general 🔒 (KPIs, gráficos, agrupaciones, carga masiva por Excel)
- `/admin.html` — Panel administrador 🔒 (OC, catálogos, tiempos de tránsito, escaneo)
- `/tracking.html` — Consulta pública de línea de tiempo (no requiere sesión, a propósito)
- `/docs` — Documentación Swagger de la API

🔒 = requiere haber iniciado sesión. Al entrar sin sesión válida, la app redirige automáticamente a `/login.html`.

**Usuario administrador por defecto** (sembrado automáticamente en el primer arranque si no existe ningún usuario todavía): definido por `ADMIN_USERNAME` / `ADMIN_PASSWORD` en `.env` (por defecto `admin` / `cambiar123`). **Cámbialo desde la pestaña "Cuenta" del panel admin** antes de exponer la app fuera de tu máquina — ver la explicación completa del sistema de autenticación en [`REVISION_ARQUITECTURA_EXPOSICION_SENA.md`](REVISION_ARQUITECTURA_EXPOSICION_SENA.md).

El login está protegido contra fuerza bruta (5 intentos fallidos por IP+usuario bloquean 15 minutos) y la carga masiva por Excel rechaza archivos de más de 5 MB o 5000 filas.

> ⚠️ **Dependencia de internet**: `index.html`, `admin.html`, `tracking.html` y `login.html` cargan Bootstrap, Bootstrap Icons y Google Fonts desde CDN. Sin conexión a internet la app funciona pero pierde estilos e íconos.

## API REST (resumen)

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/auth/login` | Iniciar sesión (setea cookie httpOnly con JWT; con rate limiting) |
| POST | `/api/auth/logout` | Cerrar sesión |
| GET | `/api/auth/me` | Usuario autenticado actual |
| POST | `/api/auth/cambiar-password` 🔒 | Cambiar la contraseña propia |
| GET | `/api/ordenes` 🔒 | Listar órdenes |
| POST | `/api/ordenes` 🔒 | Crear OC |
| POST | `/api/ordenes/escaneo` 🔒 | Registrar escaneo (avanza estado por número de OC) |
| PATCH | `/api/ordenes/{id}/avanzar` 🔒 | Avanzar al siguiente hito |
| GET | `/api/ordenes/numero/{oc}/timeline` | Línea de tiempo — **pública a propósito** |
| GET | `/api/catalogos/tiendas` 🔒 | Catálogo tiendas |
| GET | `/api/catalogos/proveedores` 🔒 | Catálogo proveedores |
| PATCH | `/api/catalogos/config-transito` 🔒 | Actualizar días estimados por hito |
| GET | `/api/dashboard/resumen` 🔒 | KPIs y agrupaciones para el cuadro general |
| GET | `/api/dashboard/plantilla-excel` 🔒 | Descargar plantilla de carga masiva |
| POST | `/api/dashboard/carga-excel` 🔒 | Importar OCs desde archivo Excel |
| GET | `/api/health` | Estado del servicio y motor de BD activo |

## Estados logísticos (secuenciales)

1. **CREACION** — Creación de OC
2. **CEDI_ORIGEN** — Proceso en CEDI Origen
3. **TRANSPORTE_INTERNACIONAL** — Transporte Internacional
4. **TRANSPORTE_CEDI_NACIONAL** — Transporte a CEDI Nacional
5. **PROCESAMIENTO_CEDI** — Procesamiento CEDI Nacional
6. **TRANSPORTE_FINAL** — Transporte Final (Última Milla)
7. **ENTREGADO** — Entregado en Tienda (cierre de la OC; ver [ADR-007](docs/decisiones/ADR-007-estado-entregado.md))

## Pruebas unitarias

```bash
cd backend
pytest tests/test_tracking.py -v
```

Las pruebas corren contra PostgreSQL, en la base exclusiva `tracking_sena_test` (`TEST_DATABASE_URL` en `.env`), según [ADR-001](docs/decisiones/ADR-001-postgresql-unico-motor.md). Por seguridad, pytest se niega a ejecutarse si esa URL no apunta a una base que termine en `_test`, porque vacía las tablas en cada prueba.

## Arquitectura

```
Cliente (HTML/JS)  →  Controlador (routes/)  →  Servicio (services/)  →  Modelo (models/)  →  PostgreSQL
```

## Estado del proyecto y auditoría técnica

`database/init.sql` documenta el diseño relacional normalizado y coincide con el esquema que
SQLAlchemy genera en ejecución: la tabla `estado_logistico` existe en ambos (con FK real desde
`orden_compra.estado_actual`, `historial_tracking.estado` y `config_transito.estado_codigo`), y
también la tabla `usuario` para el login. `app/config.py` sigue siendo la fuente de verdad para
orden, ícono y nombre de cada hito — la tabla en base de datos es su espejo para integridad
referencial, sembrada automáticamente al iniciar. Ver el detalle completo en
[`REVISION_ARQUITECTURA_EXPOSICION_SENA.md`](REVISION_ARQUITECTURA_EXPOSICION_SENA.md).

Ese mismo documento contiene la auditoría completa de seguridad, base de datos, navegabilidad y
funcionamiento, con un checklist priorizado de mejoras — es el punto de partida para entender
qué está listo y qué es una limitación conocida antes de la sustentación.
