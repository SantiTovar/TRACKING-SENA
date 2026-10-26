# Tracking Logístico OC Empresariales

TrackOC es una aplicación web para hacer seguimiento a las órdenes de compra (OC) de una empresa, desde que se crean con el proveedor hasta que llegan a la tienda de destino. Cada orden pasa por siete hitos logísticos y en cada cambio de estado queda registrado quién lo hizo y cuándo.

## Tecnologías

| Capa | Tecnología |
|------|------------|
| Backend | Python 3.11+ con FastAPI |
| Frontend | HTML5, CSS3, Bootstrap 5 y JavaScript sin frameworks |
| Base de datos | PostgreSQL con SQLAlchemy |
| Pruebas | pytest y httpx |

## Documentación

En [`docs/README.md`](docs/README.md) está el índice de la documentación: la bitácora de desarrollo, las decisiones de arquitectura (ADR) y las guías para preparar el entorno. El árbol completo de carpetas está en `ESTRUCTURA_PROYECTO.txt`.

## Requisitos

- Python 3.11 o superior
- PostgreSQL 18. Los pasos de instalación en Windows están en [`docs/entorno/instalacion_postgresql_windows.md`](docs/entorno/instalacion_postgresql_windows.md).

## Instalación

```bash
# 1. Crear y activar el entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Instalar las dependencias (incluye las de pruebas)
pip install -r requirements-dev.txt

# 3. Crear el archivo de variables de entorno
copy .env.example .env
# Poner en DATABASE_URL las credenciales reales.
# El .env no se sube al repositorio, ya está en .gitignore.

# 4. Crear la base de datos y cargar el script SQL
psql -U postgres -c "CREATE DATABASE tracking_sena;"
psql -U postgres -d tracking_sena -f database/init.sql
```

## Cómo ejecutarlo

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Luego se abre **http://localhost:8000** en el navegador. Las páginas disponibles son:

| Página | Para qué sirve | Requiere sesión |
|--------|----------------|-----------------|
| `/` | Página de inicio | No |
| `/login.html` | Inicio de sesión | No |
| `/dashboard.html` | Cuadro general: indicadores, gráficos, agrupaciones y carga masiva por Excel | Sí |
| `/admin.html` | Panel de administración: órdenes, catálogos, tiempos de tránsito y escaneo | Sí |
| `/tracking.html` | Consulta pública del estado de una orden | No |
| `/docs` | Documentación de la API (Swagger) | No |

Si alguien entra a una página protegida sin haber iniciado sesión, la aplicación lo lleva al login.

La consulta de tracking es pública porque está pensada para que cualquier persona con el número de la OC pueda ver cómo va su pedido, igual que en la página de una transportadora.

### Usuario administrador

La primera vez que arranca la aplicación, si no hay usuarios en la base de datos, se crea uno con los valores de `ADMIN_USERNAME` y `ADMIN_PASSWORD` del archivo `.env` (por defecto `admin` / `cambiar123`). Antes de publicar la aplicación hay que cambiar esa contraseña desde la pestaña "Cuenta" del panel de administración.

Para evitar ataques de fuerza bruta, el login se bloquea durante 15 minutos después de 5 intentos fallidos con la misma IP y el mismo usuario. La carga por Excel no acepta archivos de más de 5 MB ni de más de 5000 filas. El funcionamiento de la sesión está explicado en [ADR-005](docs/decisiones/ADR-005-jwt-en-cookie-httponly.md).

**Nota:** las páginas cargan Bootstrap, Bootstrap Icons y Google Fonts desde internet (CDN). Sin conexión la aplicación sigue funcionando, pero se ve sin estilos ni íconos.

## API REST

| Método | Ruta | Descripción | Requiere sesión |
|--------|------|-------------|-----------------|
| POST | `/api/auth/login` | Inicia sesión y guarda el token en una cookie httpOnly | No |
| POST | `/api/auth/logout` | Cierra la sesión | No |
| GET | `/api/auth/me` | Devuelve el usuario que inició sesión | No |
| POST | `/api/auth/cambiar-password` | Cambia la contraseña propia | Sí |
| GET | `/api/ordenes` | Lista las órdenes | Sí |
| POST | `/api/ordenes` | Crea una OC | Sí |
| POST | `/api/ordenes/escaneo` | Registra un escaneo y avanza el estado según el número de OC | Sí |
| PATCH | `/api/ordenes/{id}/avanzar` | Avanza la orden al siguiente hito | Sí |
| GET | `/api/ordenes/numero/{oc}/timeline` | Línea de tiempo de una orden (consulta pública) | No |
| GET | `/api/catalogos/tiendas` | Catálogo de tiendas | Sí |
| GET | `/api/catalogos/proveedores` | Catálogo de proveedores | Sí |
| PATCH | `/api/catalogos/config-transito` | Cambia los días estimados de cada hito | Sí |
| GET | `/api/dashboard/resumen` | Indicadores y agrupaciones del cuadro general | Sí |
| GET | `/api/dashboard/plantilla-excel` | Descarga la plantilla para la carga masiva | Sí |
| POST | `/api/dashboard/carga-excel` | Importa órdenes desde un archivo Excel | Sí |
| GET | `/api/health` | Estado del servicio y de la conexión a la base de datos | No |

## Estados logísticos

Una orden avanza siempre en este orden:

1. **CREACION**: creación de la OC
2. **CEDI_ORIGEN**: proceso en el CEDI de origen
3. **TRANSPORTE_INTERNACIONAL**: transporte internacional
4. **TRANSPORTE_CEDI_NACIONAL**: transporte al CEDI nacional
5. **PROCESAMIENTO_CEDI**: procesamiento en el CEDI nacional
6. **TRANSPORTE_FINAL**: transporte final o de última milla
7. **ENTREGADO**: la tienda recibió la mercancía y la orden se cierra (ver [ADR-007](docs/decisiones/ADR-007-estado-entregado.md))

## Pruebas

```bash
cd backend
pytest tests/test_tracking.py -v
```

Las pruebas usan una base de datos aparte, `tracking_sena_test`, que se configura en `TEST_DATABASE_URL` dentro del `.env` (ver [ADR-001](docs/decisiones/ADR-001-postgresql-unico-motor.md)). Como las pruebas vacían las tablas cada vez que corren, pytest no se ejecuta si el nombre de esa base no termina en `_test`. Así no se borran por error los datos de la base principal.

## Arquitectura

El código está organizado por capas:

```
Cliente (HTML/JS)  →  Rutas (routes/)  →  Servicios (services/)  →  Modelos (models/)  →  PostgreSQL
```

Las rutas reciben las peticiones, los servicios tienen las reglas de negocio y los modelos representan las tablas de la base de datos.

## Modelo de datos

El archivo `database/init.sql` tiene el diseño relacional normalizado y coincide con las tablas que crea SQLAlchemy al arrancar. Por ejemplo, la tabla `estado_logistico` existe en los dos lados y tiene llaves foráneas reales desde `orden_compra.estado_actual`, `historial_tracking.estado` y `config_transito.estado_codigo`. También está la tabla `usuario` para el login.

El orden, el ícono y el nombre de cada hito se definen en `app/config.py`. La tabla `estado_logistico` se llena a partir de esa configuración cuando la aplicación inicia y sirve para garantizar la integridad referencial.

El modelo relacional completo y su normalización están en [`modelo_relacional_sena.md`](modelo_relacional_sena.md).
