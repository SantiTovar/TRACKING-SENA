# Sistema de Tracking Logístico de Órdenes de Compra

Proyecto de desarrollo para la gestión y trazabilidad de órdenes de compra (OC) empresariales, permitiendo realizar el seguimiento secuencial desde el despacho en el proveedor hasta la entrega en la tienda física de destino.

---

## Tecnologías utilizadas

- **Backend:** Python 3.11+ con FastAPI
- **Base de datos:** PostgreSQL / SQLite (soporte dual con SQLAlchemy ORM)
- **Frontend:** HTML5, CSS3, Bootstrap 5 y JavaScript (Vanilla)
- **Autenticación:** Sesiones basadas en JWT y cookies seguras HttpOnly
- **Pruebas:** pytest y HTTPX

---

## Estructura del proyecto

```text
TRACKING_SENA
├── backend/
│   ├── app/
│   │   ├── models/         # Modelos de base de datos (SQLAlchemy)
│   │   ├── routes/         # Controladores de la API REST
│   │   ├── schemas/        # Validaciones de entrada/salida (Pydantic)
│   │   ├── services/       # Lógica de negocio del flujo logístico
│   │   ├── config.py       # Configuración y variables de entorno
│   │   ├── database.py     # Conexión y sesión de base de datos
│   │   ├── main.py         # Punto de inicio de la aplicación FastAPI
│   │   ├── migrate.py      # Ajustes de esquema para desarrollo
│   │   ├── rate_limit.py   # Control de intentos de inicio de sesión
│   │   ├── security.py     # Funciones de hash de claves y tokens JWT
│   │   └── seed.py         # Carga de datos iniciales (catálogos y admin)
│   ├── templates/          # Vistas renderizadas del servidor (Jinja2)
│   ├── tests/              # Pruebas unitarias
│   └── pytest.ini          # Configuración de pytest
├── database/
│   └── init.sql            # Script SQL de creación de tablas
├── frontend/
│   ├── css/                # Hojas de estilo personalizadas
│   ├── js/                 # Lógica del cliente y consumo de API
│   ├── admin.html          # Panel administrativo de catálogos y órdenes
│   ├── dashboard.html      # Cuadro general de control y reportes
│   ├── index.html          # Página principal
│   ├── login.html          # Inicio de sesión
│   └── tracking.html       # Consulta pública de línea de tiempo
├── .env.example            # Plantilla de variables de entorno
├── ESTANDAR_CODIFICACION.md # Estándar de codificación del proyecto
├── pyproject.toml          # Configuración de Ruff (estándar verificable)
├── requirements.txt        # Dependencias de Python
└── README.md
```

---

## Requisitos previos

- Python 3.11 o superior instalado.
- PostgreSQL 14+ (opcional; por defecto puede funcionar con SQLite en desarrollo).

---

## Instalación y puesta en marcha

### 1. Clonar o descargar el proyecto y entrar a la carpeta

```bash
cd TRACKING_SENA
```

### 2. Crear y activar el entorno virtual

En Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

En Linux / macOS:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar librerías requeridas

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

Copia la plantilla `.env.example` a un nuevo archivo `.env`:
```bash
copy .env.example .env
```

Por defecto, la aplicación utiliza SQLite (`sqlite:///./tracking_sena.db`) para facilitar pruebas locales. Si deseas utilizar PostgreSQL, edita la variable `DATABASE_URL` en `.env`:
```env
DATABASE_URL=postgresql://postgres:tu_password@localhost:5432/tracking_sena
```

Si usas PostgreSQL, ejecuta primero el script SQL para inicializar la base de datos:
```bash
psql -U postgres -c "CREATE DATABASE tracking_sena;"
psql -U postgres -d tracking_sena -f database/init.sql
```

### 5. Iniciar el servidor

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

La aplicación estará accesible en: **http://localhost:8000**

---

## Vistas del aplicativo

- **Inicio (`/` o `/index.html`):** Acceso rápido a las opciones de consulta y administración.
- **Tracking (`/tracking.html`):** Módulo público donde clientes o tiendas consultan el avance de su OC con el número de pedido.
- **Login (`/login.html`):** Formulario de acceso protegido contra intentos reiterados.
- **Cuadro General (`/dashboard.html`):** Panel operativo con métricas de órdenes, gráficos de distribución y carga masiva por archivo Excel.
- **Administración (`/admin.html`):** Gestión de catálogos (tiendas y proveedores), registro manual de órdenes y configuración de días estimados de tránsito.
- **Documentación interactiva API (`/docs`):** Swagger UI generado automáticamente por FastAPI.

> **Usuario inicial por defecto:**  
> Al iniciar por primera vez, el sistema crea un usuario administrador inicial:
> - **Usuario:** `admin`
> - **Contraseña:** `cambiar123` (se recomienda actualizarla desde el panel de administración).

---

## Flujo de estados logísticos

Cada orden de compra recorre secuencialmente 6 hitos:

1. **CREACION:** Registro de la orden en el sistema.
2. **CEDI_ORIGEN:** Preparación y despacho desde el centro de distribución del proveedor.
3. **TRANSPORTE_INTERNACIONAL:** Tránsito entre países (aplica para proveedores internacionales).
4. **TRANSPORTE_CEDI_NACIONAL:** Llegada a aduana/puerto y traslado al centro nacional.
5. **PROCESAMIENTO_CEDI:** Recepción, clasificación y preparación para última milla.
6. **TRANSPORTE_FINAL:** Despacho y entrega efectiva en la tienda física de destino.

---

## Pruebas automatizadas

El proyecto incluye pruebas unitarias para validar las reglas de negocio, transiciones de estado y cálculo de fechas:

```bash
cd backend
pytest tests/test_tracking.py -v
```

Las pruebas se ejecutan de manera aislada utilizando una base de datos SQLite en memoria.

---

## Estándar de codificación

El código sigue PEP 8 y PEP 257 (docstrings), verificado con [Ruff](https://docs.astral.sh/ruff/) según la configuración de `pyproject.toml`. El detalle de las reglas está en [`ESTANDAR_CODIFICACION.md`](ESTANDAR_CODIFICACION.md).

```bash
pip install ruff
ruff check .
```
