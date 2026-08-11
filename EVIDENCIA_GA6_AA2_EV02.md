# Evidencia GA6-220501096-AA2-EV02: Creación de la Estructura de la BD y Aplicación de Restricciones
### Proyecto: TrackOC Empresarial · Servicio Nacional de Aprendizaje (SENA)

---

## 1. Portada

*   **Programa de Formación:** Análisis y Desarrollo de Software (ADSO)
*   **Ficha de Caracterización:** [Número de Ficha]
*   **Competencia:** GA6-220501096 - Diseñar y construir la base de datos según los requerimientos del sistema.
*   **Evidencia:** GA6-220501096-AA2-EV02 - Creación de la estructura de la BD y aplicación de restricciones.
*   **Proyecto Formativo:** TrackOC Empresarial - Sistema de Trazabilidad Logística de Órdenes de Compra.
*   **Base de Datos Utilizada:** PostgreSQL (Motor Relacional)
*   **Aprendiz:** [Nombre del Aprendiz]
*   **Fecha de Elaboración:** Agosto 2026

---

## 2. Objetivo

Diseñar e implementar la estructura de la base de datos relacional para el sistema de tracking logístico **TrackOC Empresarial** utilizando **PostgreSQL**. La implementación se realiza aplicando las normas de normalización de bases de datos (3FN) y garantizando la integridad de los datos mediante la aplicación rigurosa de restricciones (Llaves Primarias, Llaves Foráneas, restricciones de unicidad, no nulidad y valores por defecto).

---

## 3. Arquitectura y Modelo Entidad-Relación (MER)

Aunque las guías sugieren utilizar MySQL WorkBench, para este proyecto se ha adaptado el diseño conceptual directamente al motor de **PostgreSQL**, el cual está integrado en el backend (FastAPI + SQLAlchemy) de TrackOC Empresarial.

A continuación se presenta el Modelo Entidad-Relación (Relacional) estructurado con la sintaxis de diagramación Mermaid:

```mermaid
erDiagram
    tienda {
        SERIAL id PK
        VARCHAR codigo UK
        VARCHAR nombre
        VARCHAR ciudad
        VARCHAR direccion
        BOOLEAN activa
        TIMESTAMPTZ created_at
    }

    proveedor {
        SERIAL id PK
        VARCHAR codigo UK
        VARCHAR nombre
        VARCHAR pais
        BOOLEAN activo
        TIMESTAMPTZ created_at
    }

    estado_logistico {
        SERIAL id PK
        VARCHAR codigo UK
        VARCHAR nombre
        SMALLINT orden_secuencial UK
        TEXT descripcion
    }

    agrupacion {
        SERIAL id PK
        VARCHAR codigo UK
        VARCHAR nombre
        TEXT descripcion
        TIMESTAMPTZ created_at
    }

    orden_compra {
        SERIAL id PK
        VARCHAR numero_oc UK
        DATE fecha_creacion
        INTEGER tienda_id FK
        INTEGER proveedor_id FK
        INTEGER agrupacion_id FK
        INTEGER unidades
        VARCHAR tipo_mercancia
        NUMERIC valor_declarado
        VARCHAR estado_actual FK
        INTEGER dias_transito_estimado
        DATE fecha_entrega_estimada
        TIMESTAMPTZ created_at
        TIMESTAMPTZ updated_at
    }

    historial_tracking {
        SERIAL id PK
        INTEGER orden_id FK
        VARCHAR estado FK
        TIMESTAMPTZ fecha_registro
        TEXT observaciones
        VARCHAR usuario
    }

    config_transito {
        SERIAL id PK
        VARCHAR estado_codigo FK
        INTEGER dias_estimados
    }

    %% Relaciones
    tienda ||--o{ orden_compra : "recibe"
    proveedor ||--o{ orden_compra : "despacha"
    agrupacion ||--o{ orden_compra : "contiene"
    estado_logistico ||--o{ orden_compra : "clasifica estado actual"
    orden_compra ||--o{ historial_tracking : "registra historial"
    estado_logistico ||--o{ historial_tracking : "asigna hito en historial"
    estado_logistico ||--|| config_transito : "define dias estimación"
```

---

## 4. Diccionario de Datos y Atributos

### 4.1 Tabla: `tienda`
Almacena la información de las tiendas físicas destino donde se entregan las mercancías.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Identificador interno auto-incremental. |
| `codigo` | VARCHAR(20) | UNIQUE, NOT NULL | Código único de tienda (ej: T001). |
| `nombre` | VARCHAR(150) | NOT NULL | Nombre comercial de la tienda. |
| `ciudad` | VARCHAR(100) | NOT NULL | Ciudad donde está ubicada la tienda. |
| `direccion` | VARCHAR(255) | NULL | Dirección física de la tienda. |
| `activa` | BOOLEAN | NOT NULL, DEFAULT TRUE | Estado operativo de la tienda. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Fecha de registro en el sistema con zona horaria. |

### 4.2 Tabla: `proveedor`
Almacena el catálogo de proveedores o CEDI de origen internacionales y nacionales.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Identificador interno auto-incremental. |
| `codigo` | VARCHAR(20) | UNIQUE, NOT NULL | Código único de proveedor (ej: P001). |
| `nombre` | VARCHAR(150) | NOT NULL | Razón social del proveedor. |
| `pais` | VARCHAR(100) | NOT NULL | País de origen/despacho. |
| `activo` | BOOLEAN | NOT NULL, DEFAULT TRUE | Indica si el proveedor está activo en la plataforma. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Fecha de registro con zona horaria. |

### 4.3 Tabla: `estado_logistico`
Catálogo de referencia de los 6 hitos logísticos válidos del sistema.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Identificador interno. |
| `codigo` | VARCHAR(40) | UNIQUE, NOT NULL | Identificador de texto corto del hito (ej: 'CREACION'). |
| `nombre` | VARCHAR(120) | NOT NULL | Nombre descriptivo legible (ej: 'Creación de OC'). |
| `orden_secuencial` | SMALLINT | UNIQUE, NOT NULL | Controla el flujo estrictamente lineal (1 al 6). |
| `descripcion` | TEXT | NULL | Descripción detallada de lo que sucede en el hito. |

### 4.4 Tabla: `agrupacion`
Permite asociar varias órdenes de compra en un contenedor o despacho común.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Identificador autoincremental de la agrupación. |
| `codigo` | VARCHAR(30) | UNIQUE, NOT NULL | Código único de agrupación. |
| `nombre` | VARCHAR(150) | NOT NULL | Nombre identificatorio. |
| `descripcion` | TEXT | NULL | Notas adicionales de la agrupación. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Fecha de creación. |

### 4.5 Tabla: `orden_compra`
Entidad principal del sistema que registra las órdenes de compra (OC) y su estado logístico.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Identificador de registro único. |
| `numero_oc` | VARCHAR(30) | UNIQUE, NOT NULL | Número físico o de factura de la OC (ej: OC-2026-001). |
| `fecha_creacion` | DATE | NOT NULL, DEFAULT CURRENT_DATE | Fecha de emisión de la orden. |
| `tienda_id` | INTEGER | REFERENCES tienda(id), NOT NULL | Llave foránea que asocia la tienda destino. |
| `proveedor_id` | INTEGER | REFERENCES proveedor(id), NOT NULL | Llave foránea que asocia el proveedor de origen. |
| `agrupacion_id` | INTEGER | REFERENCES agrupacion(id), NULL | Asocia la OC a una agrupación/contenedor (opcional). |
| `unidades` | INTEGER | DEFAULT 0 | Número de artículos o cajas solicitadas. |
| `tipo_mercancia` | VARCHAR(150) | NULL | Clasificación de los artículos (ej: Textil, Hogar). |
| `valor_declarado` | NUMERIC(14,2) | NULL | Valor económico declarado de la mercancía. |
| `estado_actual` | VARCHAR(40) | REFERENCES estado_logistico(codigo), NOT NULL, DEFAULT 'CREACION' | Hito actual en el que se encuentra la orden. |
| `dias_transito_estimado` | INTEGER | NULL | Cantidad de días estimados para llegar a destino. |
| `fecha_entrega_estimada` | DATE | NULL | Fecha de entrega proyectada en la tienda física. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Fecha de registro interno. |
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Fecha de última actualización del registro. |

### 4.6 Tabla: `historial_tracking`
Registra la bitácora o traza de auditoría de cada orden cada vez que avanza en el flujo.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Llave primaria de auditoría. |
| `orden_id` | INTEGER | REFERENCES orden_compra(id) ON DELETE CASCADE, NOT NULL | Relación con la orden rastreada. |
| `estado` | VARCHAR(40) | REFERENCES estado_logistico(codigo), NOT NULL | Hito registrado en este evento. |
| `fecha_registro` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Fecha y hora exacta del cambio de estado. |
| `observaciones` | TEXT | NULL | Anotaciones realizadas por el operador logístico. |
| `usuario` | VARCHAR(100) | DEFAULT 'sistema' | Usuario responsable que realizó la acción. |

### 4.7 Tabla: `config_transito`
Tabla de configuración dinámica que parametriza los días ideales de tránsito para estimar alertas.

| Nombre del Campo | Tipo de Dato | Restricciones | Descripción |
|------------------|--------------|---------------|-------------|
| `id` | SERIAL | PRIMARY KEY, NOT NULL | Identificador de fila. |
| `estado_codigo` | VARCHAR(40) | REFERENCES estado_logistico(codigo), UNIQUE, NOT NULL | Código del hito al que se le asigna el tiempo estándar. |
| `dias_estimados` | INTEGER | NOT NULL, DEFAULT 1 | Días estándar definidos para ese hito. |

---

## 5. Descripción y Justificación de las Restricciones Aplicadas

Para garantizar la **integridad referencial y de dominio** en PostgreSQL, se aplicaron las siguientes restricciones en la estructura DDL:

1.  **Llaves Primarias (`PRIMARY KEY`):**
    *   Definidas en todos los campos `id` de las tablas usando `SERIAL` (autoincremento de PostgreSQL). Garantiza que no existan tuplas duplicadas.
2.  **Restricciones de Unicidad (`UNIQUE`):**
    *   `tienda(codigo)`, `proveedor(codigo)`, `agrupacion(codigo)` y `orden_compra(numero_oc)` deben ser estrictamente únicos en el sistema para evitar ambigüedades en búsquedas e integraciones.
    *   `estado_logistico(orden_secuencial)` es único para que no existan dos hitos en la misma posición del flujo logístico.
3.  **Llaves Foráneas (`REFERENCES` / `FOREIGN KEY`):**
    *   Establecen la integridad de relación. Por ejemplo, una `orden_compra` no puede referenciar una tienda (`tienda_id`) o proveedor (`proveedor_id`) que no exista previamente.
    *   `historial_tracking` utiliza `ON DELETE CASCADE` en la relación con `orden_compra(id)`. Si se elimina una orden, su historial de tracking asociado se elimina automáticamente para no dejar registros huérfanos.
4.  **No Nulidad (`NOT NULL`):**
    *   Aplicada a campos obligatorios para la lógica del negocio (fechas, códigos, estados, relaciones).
5.  **Valores por Defecto (`DEFAULT`):**
    *   Se utiliza `DEFAULT NOW()` o `DEFAULT CURRENT_DATE` para registrar automáticamente marcas de tiempo, y valores predefinidos como `'CREACION'` para estados nuevos o `'sistema'` para auditoría de usuarios.

---

## 6. Script DDL Completo (PostgreSQL)

```sql
-- ============================================================
-- Proyecto: TrackOC Empresarial - Script DDL PostgreSQL
-- Evidencia: GA6-220501096-AA2-EV02
-- Motor de Base de Datos: PostgreSQL 14 o superior
-- ============================================================

-- Habilitar extensión en caso de uso de identificadores UUID (opcional)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Tabla: Tienda
CREATE TABLE IF NOT EXISTS tienda (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(20)  NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    ciudad          VARCHAR(100) NOT NULL,
    direccion       VARCHAR(255),
    activa          BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Tabla: Proveedor
CREATE TABLE IF NOT EXISTS proveedor (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(20)  NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    pais            VARCHAR(100) NOT NULL,
    activo          BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3. Tabla: Estado Logístico (Catálogo de referencia de hitos)
CREATE TABLE IF NOT EXISTS estado_logistico (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(40)  NOT NULL UNIQUE,
    nombre          VARCHAR(120) NOT NULL,
    orden_secuencial SMALLINT     NOT NULL UNIQUE,
    descripcion     TEXT
);

-- Inserción de los 6 Hitos Secuenciales Obligatorios
INSERT INTO estado_logistico (codigo, nombre, orden_secuencial, descripcion) VALUES
    ('CREACION',                  'Creación de OC',                  1, 'Registro inicial de la orden de compra en plataforma'),
    ('CEDI_ORIGEN',               'Proceso en CEDI Origen',          2, 'Recepción, alistamiento y despacho de mercancía en el CEDI del proveedor'),
    ('TRANSPORTE_INTERNACIONAL',  'Transporte Internacional',        3, 'Mercancía en tránsito aéreo o marítimo hacia el país destino'),
    ('TRANSPORTE_CEDI_NACIONAL',  'Transporte a CEDI Nacional',      4, 'Desaduanamiento en puerto y traslado al centro de distribución nacional'),
    ('PROCESAMIENTO_CEDI',        'Procesamiento CEDI Nacional',     5, 'Recepción, despaletizado, clasificación y empaque en CEDI nacional'),
    ('TRANSPORTE_FINAL',          'Transporte Final (Última Milla)', 6, 'Transporte local terrestre y entrega final en la tienda física destino')
ON CONFLICT (codigo) DO NOTHING;

-- 4. Tabla: Agrupación (Contenedores o envíos masivos)
CREATE TABLE IF NOT EXISTS agrupacion (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(30)  NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    descripcion     TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 5. Tabla: Orden de Compra
CREATE TABLE IF NOT EXISTS orden_compra (
    id                     SERIAL PRIMARY KEY,
    numero_oc              VARCHAR(30)  NOT NULL UNIQUE,
    fecha_creacion         DATE         NOT NULL DEFAULT CURRENT_DATE,
    tienda_id              INTEGER      NOT NULL REFERENCES tienda(id),
    proveedor_id           INTEGER      NOT NULL REFERENCES proveedor(id),
    agrupacion_id          INTEGER      REFERENCES agrupacion(id),
    unidades               INTEGER      DEFAULT 0,
    tipo_mercancia         VARCHAR(150),
    valor_declarado        NUMERIC(14, 2),
    estado_actual          VARCHAR(40)  NOT NULL DEFAULT 'CREACION' REFERENCES estado_logistico(codigo),
    dias_transito_estimado INTEGER,
    fecha_entrega_estimada DATE,
    created_at             TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at             TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Índices para mejorar rendimiento de búsquedas frecuentes
CREATE INDEX IF NOT EXISTS idx_orden_compra_numero ON orden_compra(numero_oc);
CREATE INDEX IF NOT EXISTS idx_orden_compra_estado ON orden_compra(estado_actual);

-- 6. Tabla: Historial de Tracking (Trazabilidad y auditoría de eventos)
CREATE TABLE IF NOT EXISTS historial_tracking (
    id              SERIAL PRIMARY KEY,
    orden_id        INTEGER      NOT NULL REFERENCES orden_compra(id) ON DELETE CASCADE,
    estado          VARCHAR(40)  NOT NULL REFERENCES estado_logistico(codigo),
    fecha_registro  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    observaciones   TEXT,
    usuario         VARCHAR(100) DEFAULT 'sistema'
);

CREATE INDEX IF NOT EXISTS idx_historial_orden ON historial_tracking(orden_id);
CREATE INDEX IF NOT EXISTS idx_historial_fecha ON historial_tracking(fecha_registro);

-- 7. Tabla: Configuración de Tránsito (Días ideales de entrega)
CREATE TABLE IF NOT EXISTS config_transito (
    id              SERIAL PRIMARY KEY,
    estado_codigo   VARCHAR(40)  NOT NULL UNIQUE REFERENCES estado_logistico(codigo),
    dias_estimados  INTEGER      NOT NULL DEFAULT 1
);

-- Datos por defecto para configuraciones de tránsito (días estimados por hito)
INSERT INTO config_transito (estado_codigo, dias_estimados) VALUES
    ('CREACION', 1),
    ('CEDI_ORIGEN', 3),
    ('TRANSPORTE_INTERNACIONAL', 14),
    ('TRANSPORTE_CEDI_NACIONAL', 5),
    ('PROCESAMIENTO_CEDI', 4),
    ('TRANSPORTE_FINAL', 2)
ON CONFLICT (estado_codigo) DO NOTHING;
```

---

## 7. Instrucciones para la Ejecución del Script en PostgreSQL

Para desplegar esta estructura en tu servidor PostgreSQL, sigue estos pasos:

1.  **Abrir el terminal o consola de PostgreSQL:** Puedes utilizar el Query Tool de **pgAdmin** o la línea de comandos interactiva **psql**.
2.  **Crear la base de datos:** Ejecuta el comando:
    ```sql
    CREATE DATABASE tracking_sena;
    ```
3.  **Seleccionar la base de datos recién creada:**
    *   En `psql`: `\c tracking_sena`
    *   En `pgAdmin`: Haz clic derecho sobre el servidor y abre el Query Tool apuntando a la nueva base de datos `tracking_sena`.
4.  **Copiar y pegar el script:** Pega el script DDL del punto 6 en el Query Tool y ejecuta la consulta presionando **F5** (o el botón de reproducción/rayo).
5.  **Verificar la creación de tablas:** Asegúrate de que las tablas se hayan creado en el esquema `public`. Puedes confirmarlo listando las tablas:
    *   En `psql`: `\dt`
    *   En `pgAdmin`: Expandiendo el árbol de navegación: `Databases > tracking_sena > Schemas > public > Tables`.
