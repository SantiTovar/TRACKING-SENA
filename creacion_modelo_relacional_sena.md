# EVIDENCIA: DISEÑO DEL MODELO RELACIONAL DE LA BASE DE DATOS

---

# PORTADA

**PROGRAMA DE FORMACIÓN:**  
Análisis y Desarrollo de Software (ADSO)  
Ficha de Caracterización: [Completar con número de Ficha]

**CENTRO DE FORMACIÓN:**  
Servicio Nacional de Aprendizaje (SENA)  
[Completar con nombre del Centro y Regional]

**EVIDENCIA:**  
Diseño y Creación del Modelo Relacional de la Base de Datos.

**APRENDIZ:**  
[Completar con su Nombre y Apellidos]

**INSTRUCTOR:**  
[Completar con el Nombre del Instructor]

**FECHA:**  
Julio, 2026

---

## 1. INTRODUCCIÓN

Una vez analizadas las entidades y aplicadas las reglas de normalización (1NF, 2NF y 3NF) para el sistema de trazabilidad logística **TrackOC**, el siguiente paso consiste en la implementación física y lógica del modelo de datos. Este documento presenta la materialización del modelo relacional mediante el uso de herramientas líderes en la industria de diseño de bases de datos.

Se detalla la construcción del esquema a través de dos aproximaciones técnicas:
1. **DBML (Database Markup Language)**: Un lenguaje declarativo diseñado para definir y documentar arquitecturas de bases de datos de forma visual en la herramienta web interactiva **dbdiagram.io**.
2. **SQL DDL (Data Definition Language)**: Código SQL estandarizado para la creación e importación del modelo de base de datos en motores relacionales físicos (como PostgreSQL, MySQL Workbench o phpMyAdmin).

Con esto se garantiza que el modelo conceptual se traduzca de forma exacta en una estructura de almacenamiento robusta y funcional que responda a las necesidades de **TrackOC**.

---

## 2. OBJETIVOS

### Objetivo General
Crear el diseño físico del modelo relacional de datos para el software **TrackOC**, utilizando herramientas de diagramación y lenguajes estructurados de definición de base de datos, garantizando la correcta aplicación de cardinalidades e integridad referencial.

### Objetivos Específicos
1. Traducir el análisis lógico de normalización en un diseño de base de datos relacional ejecutable.
2. Definir claves primarias (PK), claves foráneas (FK), restricciones de unicidad (UK) y tipos de datos óptimos para cada atributo.
3. Establecer las acciones referenciales de actualización y borrado en cascada para preservar la consistencia de los datos.
4. Proveer scripts en formatos estándar (DBML y SQL) para facilitar la generación visual del diagrama y la construcción física del esquema.

---

## 3. HERRAMIENTA SELECCIONADA Y METODOLOGÍA

Para el desarrollo de esta evidencia se seleccionó **dbdiagram.io** como herramienta principal de diagramación.
* **Justificación**: Es una herramienta web moderna y ágil que permite definir esquemas utilizando código declarativo (DBML). Genera de forma instantánea diagramas Entidad-Relación interactivos y limpios, facilitando la exportación a formatos gráficos (PDF, PNG, SVG) y código SQL sin necesidad de instalar suites pesadas de software.
* **Metodología de Implementación**:
  1. Definición estructurada de las tablas y campos (Tipos de datos, nulidad y llaves primarias).
  2. Configuración de relaciones y cardinalidades utilizando conectores relacionales.
  3. Declaración de reglas de integridad referencial (`ON UPDATE` y `ON DELETE`).

---

## 4. ESQUEMA DE DISEÑO EN DBML (Para dbdiagram.io)

El siguiente bloque de código DBML describe la estructura de la base de datos de **TrackOC**. Puedes copiar y pegar este código directamente en el editor de [dbdiagram.io](https://dbdiagram.io) para obtener el diagrama gráfico automáticamente.

```dbml
// ==========================================
// DEFINICIÓN DE TABLAS
// ==========================================

Table tienda {
  id integer [primary key, increment, note: "Identificador único de tienda"]
  codigo varchar(20) [unique, not null, note: "Código de sucursal (ej: T001)"]
  nombre varchar(150) [not null]
  ciudad varchar(100) [not null]
  direccion varchar(255)
  activa boolean [default: true, not null]
  
  Note: 'Tiendas físicas destino de las órdenes de compra'
}

Table proveedor {
  id integer [primary key, increment, note: "Identificador único de proveedor"]
  codigo varchar(20) [unique, not null, note: "Código de proveedor (ej: P002)"]
  nombre varchar(150) [not null]
  pais varchar(100) [not null]
  activo boolean [default: true, not null]
  
  Note: 'Proveedores o CEDIs de origen del despacho'
}

Table agrupacion {
  id integer [primary key, increment, note: "Identificador único de lote"]
  codigo varchar(30) [unique, not null, note: "Código de lote/lanzamiento"]
  nombre varchar(150) [not null]
  descripcion text
  created_at timestamp [default: `now()`, not null]
  
  Note: 'Agrupación o consolidación de órdenes de compra'
}

Table orden_compra {
  id integer [primary key, increment, note: "Identificador de la orden"]
  numero_oc varchar(30) [unique, not null, note: "Número de seguimiento de la OC"]
  fecha_creacion date [not null]
  tienda_id integer [not null, note: "Relación con la tienda destino"]
  proveedor_id integer [not null, note: "Relación con el proveedor"]
  agrupacion_id integer [note: "Relación opcional con una agrupación de carga"]
  unidades integer [default: 0]
  tipo_mercancia varchar(150)
  valor_declarado decimal(14,2)
  estado_actual varchar(40) [default: 'CREACION', not null]
  dias_transito_estimado integer
  fecha_entrega_estimada date
  created_at timestamp [default: `now()`, not null]
  updated_at timestamp [default: `now()`, not null]
  
  Note: 'Orden de compra principal con metadatos logísticos'
}

Table historial_tracking {
  id integer [primary key, increment, note: "Identificador único de evento"]
  orden_id integer [not null, note: "Vínculo con la orden de compra"]
  estado varchar(40) [not null, note: "Hito logístico registrado"]
  fecha_registro timestamp [default: `now()`, not null]
  observaciones text
  usuario varchar(100) [default: 'sistema']
  
  Note: 'Registro histórico de auditoría de la orden'
}

Table config_transito {
  id integer [primary key, increment]
  estado_codigo varchar(40) [unique, not null, note: "Código de hito logístico"]
  dias_estimados integer [default: 1, not null]
  
  Note: 'Parametrización global de días por hito'
}

// ==========================================
// DEFINICIÓN DE RELACIONES (CARDINALIDADES)
// ==========================================

Ref: tienda.id < orden_compra.tienda_id [update: cascade, delete: restrict]
Ref: proveedor.id < orden_compra.proveedor_id [update: cascade, delete: restrict]
Ref: agrupacion.id < orden_compra.agrupacion_id [update: cascade, delete: set null]
Ref: orden_compra.id < historial_tracking.orden_id [update: cascade, delete: cascade]
```

---

## 5. SCRIPT DE CREACIÓN FÍSICA EN SQL DDL

El siguiente script en SQL estándar permite crear físicamente la base de datos y sus restricciones en sistemas gestores de bases de datos relacionales (RDBMS) como PostgreSQL o MySQL:

```sql
-- 1. Crear tabla Tienda
CREATE TABLE tienda (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    ciudad VARCHAR(100) NOT NULL,
    direccion VARCHAR(255),
    activa BOOLEAN DEFAULT TRUE NOT NULL
);

-- 2. Crear tabla Proveedor
CREATE TABLE proveedor (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    pais VARCHAR(100) NOT NULL,
    activo BOOLEAN DEFAULT TRUE NOT NULL
);

-- 3. Crear tabla Agrupación
CREATE TABLE agrupacion (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(30) UNIQUE NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    descripcion TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- 4. Crear tabla Orden de Compra (Entidad Central)
CREATE TABLE orden_compra (
    id SERIAL PRIMARY KEY,
    numero_oc VARCHAR(30) UNIQUE NOT NULL,
    fecha_creacion DATE NOT NULL,
    tienda_id INTEGER NOT NULL,
    proveedor_id INTEGER NOT NULL,
    agrupacion_id INTEGER,
    unidades INTEGER DEFAULT 0,
    tipo_mercancia VARCHAR(150),
    valor_declarado NUMERIC(14, 2),
    estado_actual VARCHAR(40) DEFAULT 'CREACION' NOT NULL,
    dias_transito_estimado INTEGER,
    fecha_entrega_estimada DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    
    -- Claves Foráneas e Integridad Referencial
    CONSTRAINT fk_orden_tienda 
        FOREIGN KEY (tienda_id) REFERENCES tienda(id) 
        ON UPDATE CASCADE ON DELETE RESTRICT,
        
    CONSTRAINT fk_orden_proveedor 
        FOREIGN KEY (proveedor_id) REFERENCES proveedor(id) 
        ON UPDATE CASCADE ON DELETE RESTRICT,
        
    CONSTRAINT fk_orden_agrupacion 
        FOREIGN KEY (agrupacion_id) REFERENCES agrupacion(id) 
        ON UPDATE CASCADE ON DELETE SET NULL
);

-- 5. Crear tabla Historial de Tracking (Auditoría)
CREATE TABLE historial_tracking (
    id SERIAL PRIMARY KEY,
    orden_id INTEGER NOT NULL,
    estado VARCHAR(40) NOT NULL,
    fecha_registro TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    observaciones TEXT,
    usuario VARCHAR(100) DEFAULT 'sistema',
    
    -- Clave Foránea con Borrado en Cascada
    CONSTRAINT fk_historial_orden 
        FOREIGN KEY (orden_id) REFERENCES orden_compra(id) 
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- 6. Crear tabla Configuración de Tránsito
CREATE TABLE config_transito (
    id SERIAL PRIMARY KEY,
    estado_codigo VARCHAR(40) UNIQUE NOT NULL,
    dias_estimados INTEGER DEFAULT 1 NOT NULL
);
```

---

## 6. ANÁLISIS DE RESTRICCIONES DE INTEGRIDAD REFERENCIAL

El modelo físico implementa restricciones estrictas para evitar registros huérfanos o inconsistencias al momento de modificar o eliminar datos:

1. **`ON UPDATE CASCADE`**: Si la llave primaria (`id`) de una tienda, proveedor, agrupación u orden de compra llega a cambiar, el cambio se propaga de manera automática a todas las llaves foráneas correspondientes.
2. **`ON DELETE RESTRICT` (en Tiendas y Proveedores)**: Evita que un operario elimine una tienda o un proveedor del catálogo si existen órdenes de compra registradas vinculadas a ellos. Esto protege la coherencia histórica de las transacciones.
3. **`ON DELETE SET NULL` (en Agrupaciones)**: Si se decide eliminar una agrupación o lote, la orden de compra no se borra; simplemente se desvincula del lote colocando su campo `agrupacion_id` como `NULL` (vacío).
4. **`ON DELETE CASCADE` (en Historial de Tracking)**: Si se elimina definitivamente una orden de compra, no tiene sentido conservar sus eventos de seguimiento. Por lo tanto, el gestor de base de datos borra automáticamente todas las filas hijas del historial de tracking vinculadas a dicha orden.

---

## 7. PASOS PARA GENERAR EL REPORTE GRÁFICO FINAL

Para presentar el diagrama de forma profesional como anexo o imagen en tu entrega:
1. Ingresa a la herramienta web gratuita: **[dbdiagram.io](https://dbdiagram.io)**.
2. Borra el código de ejemplo del panel de la izquierda.
3. Copia y pega el código **DBML** suministrado en la **Sección 4** de este documento.
4. Verás cómo la herramienta dibuja automáticamente el diagrama físico relacional en el panel derecho, ordenando las entidades y conectándolas mediante líneas que marcan la cardinalidad (el extremo con `1` y la pata de gallo `*` para `Muchos`).
5. Haz clic en el botón superior **"Export"** y selecciona **"Export to PDF"** o **"Export to PNG"** para obtener el archivo final listo para adjuntar en tu evidencia.
