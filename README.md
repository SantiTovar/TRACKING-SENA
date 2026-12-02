# Tracking Logístico

Aplicación web para registrar órdenes de compra (OC) y hacerles seguimiento desde el proveedor hasta la tienda de destino. Es el proyecto formativo del programa Análisis y Desarrollo de Software (ADSO) del SENA.

- Aplicación publicada: https://tracking-sena.onrender.com
- Autores: Andrés Santiago Tovar Sanabria y Lizeth Cortes Barbosa

## Funcionalidades

- Registro de OC desde el panel o por carga masiva con un archivo Excel.
- Seguimiento por seis hitos: creación, CEDI de origen, transporte internacional, transporte a CEDI nacional, procesamiento en CEDI y transporte final. Cada avance queda en el historial con fecha, observación y usuario.
- Cálculo de días de tránsito y fecha estimada de entrega según el hito y el país del proveedor.
- Consulta pública de una OC por su número, sin iniciar sesión.
- Cuadro general con OC vencidas y por vencer, y totales por estado, proveedor, ciudad y agrupación.
- Administración de tiendas, proveedores y días de tránsito por hito.
- Formulario web de escaneo para avanzar una OC (exige sesión de administrador).
- Dos roles: **administrador** (opera todo) y **usuario** (solo consulta).
- Servicio web de registro e inicio de sesión en `/api/acceso`.

## Tecnologías

| Parte | Tecnología |
| --- | --- |
| Backend | Python 3.11+, FastAPI, SQLAlchemy, Pydantic |
| Base de datos | PostgreSQL (también en las pruebas automatizadas) |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5, Chart.js |
| Plantillas del servidor | Jinja2 (formulario de escaneo) |
| Seguridad | bcrypt para contraseñas, JWT en cookie HttpOnly |
| Pruebas | pytest y HTTPX |
| Despliegue | Render |

## Estructura

```text
TRACKING-SENA/
├── backend/
│   ├── app/
│   │   ├── models/      Entidades de la base de datos (SQLAlchemy)
│   │   ├── routes/      Endpoints de la API y del formulario web
│   │   ├── schemas/     Validación de entrada y salida (Pydantic)
│   │   ├── services/    Lógica de negocio
│   │   ├── config.py    Configuración y variables de entorno
│   │   ├── database.py  Conexión y sesión de base de datos
│   │   ├── main.py      Arranque de la aplicación
│   │   ├── migrate.py   Ajustes de esquema al iniciar
│   │   ├── rate_limit.py
│   │   ├── security.py  Contraseñas, tokens JWT y control de sesión
│   │   └── seed.py      Datos iniciales (estados, catálogos y administrador)
│   ├── templates/       escaneo_web.html
│   ├── tests/           Pruebas automatizadas
│   └── pytest.ini
├── database/
│   └── init.sql         Creación de tablas y datos iniciales en PostgreSQL
├── frontend/
│   ├── css/
│   ├── js/
│   ├── index.html       Inicio
│   ├── tracking.html    Consulta pública de una OC
│   ├── login.html       Inicio de sesión
│   ├── dashboard.html   Cuadro general
│   └── admin.html       Administración
├── .env.example
├── pyproject.toml       Reglas de estilo (Ruff)
├── requirements.txt
├── TrackingLogistico_AA5_EV02.postman_collection.json   Servicio de acceso
└── TrackingLogistico_AA5_EV04.postman_collection.json   API completa
```

## Instalación local

Requisitos: Python 3.11 o superior y, si se va a usar, PostgreSQL 14 o superior.

1. Clonar el repositorio y entrar a la carpeta:

   ```bash
   git clone https://github.com/SantiTovar/TRACKING-SENA.git
   cd TRACKING-SENA
   ```

2. Crear y activar el entorno virtual.

   Windows (PowerShell):

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   Linux o macOS:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Instalar las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

4. Crear el archivo `.env` a partir de la plantilla y ajustar `DATABASE_URL` y `SECRET_KEY`:

   ```bash
   copy .env.example .env
   ```

   La plantilla apunta a PostgreSQL, que es el motor en todos los ambientes.

5. Si se usa PostgreSQL, crear la base de datos y sus tablas:

   ```bash
   psql -U postgres -c "CREATE DATABASE tracking_sena;"
   psql -U postgres -d tracking_sena -f database/init.sql
   ```

   Al iniciar, la aplicación también crea las tablas que falten y carga los datos iniciales.

6. Iniciar el servidor:

   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```

   La aplicación queda en http://localhost:8000 y la documentación de la API en http://localhost:8000/docs.

En el primer arranque se crea el usuario administrador definido en `ADMIN_USERNAME` y `ADMIN_PASSWORD` (por defecto `admin` / `cambiar123`). Cambia esa contraseña desde el panel antes de publicar la aplicación.

## Roles y cuentas

| Rol | Puede |
| --- | --- |
| `administrador` | Todo: crear y avanzar OC, escanear, cargar Excel, administrar tiendas, proveedores y tiempos |
| `usuario` | Solo consultar: cuadro general, listados, detalle e historial. Las acciones que modifican datos no aparecen en pantalla y la API las rechaza con 403 |

Al arrancar se crean estas cuentas si no existen. La contraseña de cada una se define como variable de entorno; si falta, esa cuenta no se crea. Una cuenta que ya existe no se modifica.

| Usuario | Rol | Variable con la contraseña |
| --- | --- | --- |
| `admin` (o el de `ADMIN_USERNAME`) | administrador | `ADMIN_PASSWORD` |
| `coordinador` | administrador | `COORDINADOR_PASSWORD` |
| `consulta` | usuario | `CONSULTA_PASSWORD` |
| `gerencia` | usuario | `GERENCIA_PASSWORD` |

## Datos de demostración

Con `CARGAR_DATOS_DEMO=true` (valor por defecto), al arrancar se cargan 20 OC de ejemplo (números `4500091001` a `4500091020`) repartidas en los seis hitos y en todos los niveles de urgencia: vencidas, urgentes, próximas, en fecha y entregadas. Las fechas se calculan a partir del día actual, así que la demo siempre se ve completa. La carga es idempotente: si una OC ya existe, no se toca. Para no cargarlas, `CARGAR_DATOS_DEMO=false`.

## Páginas y rutas

| Ruta | Descripción | Acceso |
| --- | --- | --- |
| `/` | Inicio | Público |
| `/tracking.html` | Consulta de una OC por número | Público |
| `/login.html` | Inicio de sesión | Público |
| `/dashboard.html` | Cuadro general | Con sesión |
| `/admin.html` | Órdenes, tiendas, proveedores, tiempos, escaneo y cuenta | Con sesión |
| `/web/escaneo` | Formulario web de escaneo | Con sesión |
| `/docs` | Documentación interactiva de la API (Swagger) | Público |
| `/api/health` | Estado del servicio | Público |

## API

| Grupo | Prefijo | Uso |
| --- | --- | --- |
| Autenticación | `/api/auth` | Inicio y cierre de sesión, usuario actual y cambio de contraseña |
| Servicio de acceso | `/api/acceso` | Registro e inicio de sesión de cuentas externas |
| Órdenes de compra | `/api/ordenes` | Registro, consulta, escaneo, avance de hito y línea de tiempo |
| Catálogos | `/api/catalogos` | Tiendas, proveedores y días de tránsito |
| Cuadro general | `/api/dashboard` | Indicadores, agrupaciones y carga desde Excel |

El detalle de cada endpoint, con sus datos de entrada y salida, está en `/docs`.

## Pruebas

```bash
cd backend
python -m pytest -v
```

Las 137 pruebas corren contra PostgreSQL, en una base exclusiva definida en `TEST_DATABASE_URL` (por ejemplo `tracking_sena_test`). Antes de cada prueba se vacían las tablas, por eso pytest se niega a ejecutarse si esa base no termina en `_test` o es la misma de la aplicación. En Windows, si el Control de aplicaciones bloquea `pytest.exe`, se ejecutan igual con `python -m pytest`.

Las colecciones de Postman de la raíz sirven para probar la API a mano: `TrackingLogistico_AA5_EV02` cubre el servicio de acceso y `TrackingLogistico_AA5_EV04` el resto de la API. Para usarlas contra la versión publicada, cambia la variable `baseUrl` por `https://tracking-sena.onrender.com`.

## Estilo de código

El código sigue PEP 8 y PEP 257, con las reglas de `pyproject.toml`. Para revisarlo:

```bash
pip install ruff
ruff check .
```

## Despliegue en Render

La aplicación corre en un Web Service de Render conectado a este repositorio y a una base PostgreSQL de Render.

- Comando de construcción: `pip install -r requirements.txt`
- Comando de inicio: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Variables de entorno: las mismas de `.env.example`. `DATABASE_URL` es la URL interna de la base de Render; en producción conviene `COOKIE_SECURE=true` y una `SECRET_KEY` propia. Para las cuentas de demostración, `COORDINADOR_PASSWORD`, `CONSULTA_PASSWORD` y `GERENCIA_PASSWORD`. `TEST_DATABASE_URL` no hace falta en Render.

En el plan gratuito el servicio se suspende cuando no recibe visitas, y la primera carga después de un rato puede tardar alrededor de un minuto.
