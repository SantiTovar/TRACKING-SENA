# Tracking Logístico OC Empresariales

Aplicación web para trazabilidad de órdenes de compra desde el proveedor hasta la tienda física destino.

## Stack

| Capa | Tecnología |
|------|------------|
| Backend | Python 3.11+ / FastAPI |
| Frontend | HTML5, CSS3, Bootstrap 5, Vanilla JS |
| Base de datos | PostgreSQL + SQLAlchemy |
| Tests | pytest + httpx |

## Estructura del proyecto

Ver archivo `ESTRUCTURA_PROYECTO.txt` para el árbol completo de directorios.

## Requisitos previos

- Python 3.11 o superior
- PostgreSQL 14+

## Instalación

```bash
# 1. Crear entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Instalar dependencias
pip install -r requirements.txt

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

- `/` — Página de inicio
- `/dashboard.html` — Cuadro general (KPIs, gráficos, agrupaciones, carga masiva por Excel)
- `/admin.html` — Panel administrador (OC, catálogos, tiempos de tránsito, escaneo)
- `/tracking.html` — Consulta pública de línea de tiempo
- `/docs` — Documentación Swagger de la API

> ⚠️ **Nota de seguridad**: ninguna de estas rutas ni los endpoints de la API tienen autenticación. Es una limitación conocida del proyecto (ver [`REVISION_ARQUITECTURA_EXPOSICION_SENA.md`](REVISION_ARQUITECTURA_EXPOSICION_SENA.md)), no un descuido no documentado.

> ⚠️ **Dependencia de internet**: `index.html`, `admin.html` y `tracking.html` cargan Bootstrap, Bootstrap Icons y Google Fonts desde CDN. Sin conexión a internet la app funciona pero pierde estilos e íconos.

## API REST (resumen)

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/ordenes` | Listar órdenes |
| POST | `/api/ordenes` | Crear OC |
| POST | `/api/ordenes/escaneo` | Registrar escaneo (avanza estado por número de OC) |
| PATCH | `/api/ordenes/{id}/avanzar` | Avanzar al siguiente hito |
| GET | `/api/ordenes/numero/{oc}/timeline` | Línea de tiempo |
| GET | `/api/catalogos/tiendas` | Catálogo tiendas |
| GET | `/api/catalogos/proveedores` | Catálogo proveedores |
| PATCH | `/api/catalogos/config-transito` | Actualizar días estimados por hito |
| GET | `/api/dashboard/resumen` | KPIs y agrupaciones para el cuadro general |
| GET | `/api/dashboard/plantilla-excel` | Descargar plantilla de carga masiva |
| POST | `/api/dashboard/carga-excel` | Importar OCs desde archivo Excel |
| GET | `/api/health` | Estado del servicio y motor de BD activo |

## Estados logísticos (secuenciales)

1. **CREACION** — Creación de OC
2. **CEDI_ORIGEN** — Proceso en CEDI Origen
3. **TRANSPORTE_INTERNACIONAL** — Transporte Internacional
4. **TRANSPORTE_CEDI_NACIONAL** — Transporte a CEDI Nacional
5. **PROCESAMIENTO_CEDI** — Procesamiento CEDI Nacional
6. **TRANSPORTE_FINAL** — Transporte Final (Última Milla)

## Pruebas unitarias

```bash
cd backend
pytest tests/test_tracking.py -v
```

Las pruebas usan SQLite en memoria; no requieren PostgreSQL.

## Arquitectura

```
Cliente (HTML/JS)  →  Controlador (routes/)  →  Servicio (services/)  →  Modelo (models/)  →  PostgreSQL
```

## Estado del proyecto y auditoría técnica

`database/init.sql` documenta el diseño relacional normalizado (incluye la tabla `estado_logistico`
con FK real), usado como evidencia académica de modelado. El esquema que SQLAlchemy genera en
ejecución es equivalente en las tablas de negocio, pero mantiene el catálogo de estados como
constante Python (`app/config.py`) en lugar de una tabla — ver el detalle en
[`REVISION_ARQUITECTURA_EXPOSICION_SENA.md`](REVISION_ARQUITECTURA_EXPOSICION_SENA.md).

Ese mismo documento contiene la auditoría completa de seguridad, base de datos, navegabilidad y
funcionamiento, con un checklist priorizado de mejoras — es el punto de partida para entender
qué está listo y qué es una limitación conocida antes de la sustentación.
