# EVIDENCIA: GA6-220501096-AA1-EV01

---

# PORTADA

**PROGRAMA DE FORMACIÓN:**  
Análisis y Desarrollo de Software (ADSO)  
Ficha de Caracterización: [Completar con número de Ficha]

**CENTRO DE FORMACIÓN:**  
Servicio Nacional de Aprendizaje (SENA)  
[Completar con nombre del Centro y Regional]

**EVIDENCIA:**  
GA6-220501096-AA1-EV01: Resolución de problemas aplicando el modelo relacional, cardinalidad y normalización.

**APRENDIZ:**  
[Completar con su Nombre y Apellidos]

**INSTRUCTOR:**  
[Completar con el Nombre del Instructor]

**FECHA:**  
Julio, 2026

---

## 1. INTRODUCCIÓN

En la ingeniería de software moderna, la persistencia y la consistencia de la información son pilares críticos para el éxito operativo. Para el sistema **TrackOC** —un software empresarial enfocado en la trazabilidad logística de Órdenes de Compra (OC) desde los proveedores hasta las tiendas físicas de destino— la base de datos es el motor que permite orquestar hitos, programar alertas y consolidar indicadores operativos en tiempo real.

Una base de datos mal diseñada conduce invariablemente a anomalías de inserción, actualización y borrado de información, así como a una alarmante redundancia de datos. El presente informe documenta la resolución del almacenamiento de datos para **TrackOC** mediante la aplicación formal del **Modelo Relacional**, el análisis de **Cardinalidad** y las reglas de **Normalización** (1NF, 2NF y 3NF), asegurando un esquema lógico altamente estructurado, optimizado e íntegro.

---

## 2. OBJETIVOS

### Objetivo General
Diseñar y documentar la arquitectura lógica de la base de datos para el sistema de trazabilidad logística **TrackOC**, aplicando el modelo relacional, la definición de cardinalidades y las reglas de normalización de datos.

### Objetivos Específicos
1. Identificar las entidades clave, atributos y restricciones del dominio logístico de la aplicación.
2. Analizar y aplicar el proceso de normalización hasta la Tercera Forma Normal (3NF) a partir de una estructura plana (desnormalizada).
3. Definir y justificar las cardinalidades de las relaciones existentes entre las entidades.
4. Generar el esquema de base de datos relacional y su correspondiente diagrama Entidad-Relación (MER).

---

## 3. ANÁLISIS DEL MODELO A DESARROLLAR: APLICACIÓN DE NORMALIZACIÓN

Para entender la necesidad de normalizar, partiremos de una **"Tabla Plana" (Estado Desnormalizado)** que almacena toda la información del sistema en un único registro. 

### Estado Inicial (Desnormalizado)
Imagine una tabla unificada con las siguientes columnas:
* `numero_oc`, `fecha_creacion`, `unidades`, `tipo_mercancia`, `valor_declarado`, `estado_actual_oc`, `dias_transito_estimado_oc`, `fecha_entrega_estimada`
* `codigo_tienda`, `nombre_tienda`, `ciudad_tienda`, `direccion_tienda`
* `codigo_proveedor`, `nombre_proveedor`, `pais_proveedor`
* `codigo_agrupacion`, `nombre_agrupacion`, `descripcion_agrupacion`
* `fecha_evento_tracking`, `estado_evento`, `observaciones_evento`, `usuario_evento`

**Problemas detectados:**
* **Redundancia severa:** Si se registran 100 órdenes de compra destinadas a la misma tienda, se repetirán los datos de nombre, ciudad y dirección de la tienda 100 veces.
* **Anomalías de actualización:** Si un proveedor cambia de nombre, se debe modificar en todas las filas de órdenes de compra donde aparezca. Si se olvida una fila, los datos quedarán inconsistentes.
* **Anomalías de eliminación:** Si se elimina la única orden de compra asociada a una agrupación o lote, se perderá la información de la existencia misma de ese lote.

---

### Paso 1: Primera Forma Normal (1NF)
**Requisito:** Los atributos deben ser atómicos (no multivalor ni compuestos), no deben existir grupos repetitivos y debe haber una clave primaria definida.

* En la tabla plana original, los eventos de tracking (historial) representan un grupo repetitivo por cada orden de compra (una orden pasa por múltiples hitos en diferentes fechas).
* Para cumplir con la 1NF, separamos el historial de seguimiento en una estructura aparte (`historial_tracking`), en la que cada registro es atómico y representa un único hito logístico alcanzado por una orden en una fecha/hora específica.
* Definimos claves primarias simples (`id` autoincremental) para garantizar la unicidad de cada tupla en cada tabla.

---

### Paso 2: Segunda Forma Normal (2NF)
**Requisito:** Cumplir con la 1NF y asegurar que todos los atributos no clave dependan por completo de la clave primaria (eliminando dependencias parciales en claves compuestas).

* Dado que el esquema propuesto utiliza identificadores únicos numéricos simples (`id` autoincrementales) como claves primarias en lugar de llaves compuestas, la 2NF se satisface de forma natural. 
* Sin embargo, el concepto central se aplica al separar las entidades independientes (catálogos) que tienen su propio ciclo de vida:
  * **Tienda**: Depende de su propio identificador.
  * **Proveedor**: Depende de su propio identificador.
  * **Agrupacion**: Depende de su propio identificador.
* De este modo, los datos demográficos de una tienda (`nombre`, `ciudad`, `direccion`) o de un proveedor (`nombre`, `pais`) ya no residen en la tabla de órdenes de compra, eliminando la redundancia.

---

### Paso 3: Tercera Forma Normal (3NF)
**Requisito:** Cumplir con la 2NF y eliminar cualquier dependencia transitiva. Los atributos que no forman parte de la clave no deben depender de otros atributos no clave; deben depender directa y únicamente de la clave primaria.

* En la tabla de `orden_compra`, no debemos almacenar campos como el nombre del proveedor o la ciudad de la tienda. 
* Si se incluyera el campo `ciudad_tienda` en la tabla `orden_compra`, existiría una dependencia transitiva:
  `id_orden` &rarr; `tienda_id` &rarr; `ciudad_tienda`.
* Al normalizar, la tabla `orden_compra` solo retiene la clave foránea `tienda_id`. Para conocer la ciudad, se realiza una consulta vinculada (JOIN) a la tabla `tienda`. Lo mismo aplica para `proveedor_id` y `agrupacion_id`.
* Todos los atributos no clave de cada tabla dependen exclusivamente de su clave primaria correspondiente (Identidad de entidad pura).

---

## 4. MODELO RELACIONAL DETALLADO

A continuación, se presenta la especificación técnica de las tablas que componen la base de datos del sistema **TrackOC**, alineada con el motor relacional implementado en el backend:

### 1. Tabla: `tienda`
Almacena las tiendas físicas destino de los pedidos.

| Atributo | Tipo de Dato | Restricción / Nulidad | Descripción |
| :--- | :--- | :--- | :--- |
| **id** (PK) | Integer | Autoincremental, NOT NULL | Identificador único del registro. |
| **codigo** | String(20) | UNIQUE, NOT NULL | Código único de tienda (ej: T001). |
| **nombre** | String(150) | NOT NULL | Nombre de la sucursal. |
| **ciudad** | String(100) | NOT NULL | Ciudad donde se ubica. |
| **direccion**| String(255) | NULL | Dirección física de la tienda. |
| **activa** | Boolean | NOT NULL, Default: True | Estado lógico de la sucursal. |

### 2. Tabla: `proveedor`
Almacena los proveedores logísticos o centros de distribución de origen.

| Atributo | Tipo de Dato | Restricción / Nulidad | Descripción |
| :--- | :--- | :--- | :--- |
| **id** (PK) | Integer | Autoincremental, NOT NULL | Identificador único del registro. |
| **codigo** | String(20) | UNIQUE, NOT NULL | Código único de proveedor (ej: P002). |
| **nombre** | String(150) | NOT NULL | Razón social del proveedor. |
| **pais** | String(100) | NOT NULL | País de origen del despacho. |
| **activo** | Boolean | NOT NULL, Default: True | Estado lógico del proveedor. |

### 3. Tabla: `agrupacion`
Almacena la información de lotes, embarques o contenedores que agrupan varias OCs.

| Atributo | Tipo de Dato | Restricción / Nulidad | Descripción |
| :--- | :--- | :--- | :--- |
| **id** (PK) | Integer | Autoincremental, NOT NULL | Identificador único de agrupación. |
| **codigo** | String(30) | UNIQUE, NOT NULL | Código del lote de embarque (ej: EMB-01). |
| **nombre** | String(150) | NOT NULL | Nombre descriptivo del lote. |
| **descripcion**| Text | NULL | Detalles o notas sobre la carga. |
| **created_at**| DateTime | NOT NULL, Default: func.now() | Fecha y hora de registro de agrupación. |

### 4. Tabla: `orden_compra`
Entidad principal del sistema que registra las transacciones de importación y compras.

| Atributo | Tipo de Dato | Restricción / Nulidad | Descripción |
| :--- | :--- | :--- | :--- |
| **id** (PK) | Integer | Autoincremental, NOT NULL | Identificador único de la orden. |
| **numero_oc** | String(30) | UNIQUE, NOT NULL | Código de barra/referencia de la OC. |
| **fecha_creacion**| Date | NOT NULL | Fecha de expedición de la orden. |
| **tienda_id** (FK)| Integer | NOT NULL | Clave foránea referenciando a `tienda.id`. |
| **proveedor_id** (FK)| Integer | NOT NULL | Clave foránea referenciando a `proveedor.id`. |
| **agrupacion_id** (FK)| Integer | NULL | Clave foránea referenciando a `agrupacion.id`. |
| **unidades** | Integer | NULL, Default: 0 | Cantidad de artículos en la orden. |
| **tipo_mercancia**| String(150)| NULL | Categorización del producto. |
| **valor_declarado**| Numeric(14,2)| NULL | Costo económico total de la orden. |
| **estado_actual**| String(40) | NOT NULL, Default: "CREACION" | Fase del flujo en la que se encuentra la OC. |
| **dias_transito_estimado**| Integer | NULL | Total de días estimados calculados por hitos. |
| **fecha_entrega_estimada**| Date | NULL | Fecha de arribo calculada. |
| **created_at**| DateTime | NOT NULL, Default: func.now() | Fecha de registro en base de datos. |
| **updated_at**| DateTime | NOT NULL, Default: func.now() | Fecha de última actualización. |

### 5. Tabla: `historial_tracking`
Registra la auditoría cronológica del ciclo de vida logístico de cada orden.

| Atributo | Tipo de Dato | Restricción / Nulidad | Descripción |
| :--- | :--- | :--- | :--- |
| **id** (PK) | Integer | Autoincremental, NOT NULL | Identificador único de evento. |
| **orden_id** (FK)| Integer | NOT NULL, ON DELETE: CASCADE | Clave foránea referenciando a `orden_compra.id`. |
| **estado** | String(40) | NOT NULL | Hito alcanzado (ej: CEDI_ORIGEN). |
| **fecha_registro**| DateTime | NOT NULL, Default: func.now() | Fecha y hora en que ocurrió el hito. |
| **observaciones**| Text | NULL | Anotaciones agregadas por el operario. |
| **usuario** | String(100) | NULL, Default: "sistema" | Nombre de usuario que ejecutó el cambio. |

### 6. Tabla: `config_transito`
Tabla de parametrización para definir los días estándar de duración por hito.

| Atributo | Tipo de Dato | Restricción / Nulidad | Descripción |
| :--- | :--- | :--- | :--- |
| **id** (PK) | Integer | Autoincremental, NOT NULL | Identificador de configuración. |
| **estado_codigo**| String(40) | UNIQUE, NOT NULL | Código interno del hito. |
| **dias_estimados**| Integer | NOT NULL, Default: 1 | Número de días que toma cruzar esta etapa. |

---

## 5. CARDINALIDAD Y RELACIONES

La cardinalidad establece la cantidad de ocurrencias de una entidad que se pueden asociar con ocurrencias de otra entidad.

### 1. Relación: `Tienda` (1) &harr; (N) `OrdenCompra`
* **Definición:** Una tienda física de destino puede recibir múltiples órdenes de compra a lo largo del tiempo. Sin embargo, una orden de compra específica se despacha con destino a una y solo una tienda.
* **Cardinalidad:** **1 a Muchos (1:N)**. La clave primaria `tienda.id` se traslada como clave foránea a `orden_compra.tienda_id`.

### 2. Relación: `Proveedor` (1) &harr; (N) `OrdenCompra`
* **Definición:** Un proveedor o centro de distribución de origen puede emitir y despachar un volumen indeterminado de órdenes de compra. En contraposición, una orden de compra posee un único proveedor de procedencia.
* **Cardinalidad:** **1 a Muchos (1:N)**. La clave primaria `proveedor.id` se inserta como clave foránea a `orden_compra.proveedor_id`.

### 3. Relación: `Agrupacion` (1) &harr; (0..N) `OrdenCompra`
* **Definición:** Una agrupación o lote puede contener múltiples órdenes de compra consolidadas para optimizar el transporte (embarque unificado). Por otro lado, una orden de compra puede no estar agrupada aún (nula) o pertenecer a lo sumo a una agrupación.
* **Cardinalidad:** **1 a Muchos Opcional (0..1:N)**. La clave primaria `agrupacion.id` se enlaza en `orden_compra.agrupacion_id` admitiendo valores nulos (`nullable=True`).

### 4. Relación: `OrdenCompra` (1) &harr; (N) `HistorialTracking`
* **Definición:** Una orden de compra acumula eventos de trazabilidad a medida que avanza en la cadena de suministro, resultando en un historial de múltiples estados. Cada evento o fila de historial de tracking pertenece en exclusiva a una única orden de compra.
* **Cardinalidad:** **1 a Muchos (1:N)**. Se define una clave foránea `orden_id` en `historial_tracking` que referencia a `orden_compra.id`. Cuenta con eliminación en cascada (`ON DELETE CASCADE`), garantizando que si se borra una orden, se borre automáticamente todo su historial asociado.

---

## 6. DIAGRAMA ENTIDAD-RELACIÓN (MER)

El siguiente diagrama en notación de pata de gallo (Crow's Foot) ilustra gráficamente el modelo relacional del sistema **TrackOC**, incluyendo claves primarias (PK), claves foráneas (FK) e índices únicos (UK):

```mermaid
erDiagram
    TIENDA ||--o{ ORDEN_COMPRA : "recibe (1:N)"
    PROVEEDOR ||--o{ ORDEN_COMPRA : "despacha (1:N)"
    AGRUPACION ||--o{ ORDEN_COMPRA : "agrupa (0..1:N)"
    ORDEN_COMPRA ||--o{ HISTORIAL_TRACKING : "registra (1:N)"
    
    TIENDA {
        int id PK
        string codigo UK
        string nombre
        string ciudad
        string direccion
        boolean activa
    }
    
    PROVEEDOR {
        int id PK
        string codigo UK
        string nombre
        string pais
        boolean activo
    }
    
    AGRUPACION {
        int id PK
        string codigo UK
        string nombre
        text descripcion
        datetime created_at
    }
    
    ORDEN_COMPRA {
        int id PK
        string numero_oc UK
        date fecha_creacion
        int tienda_id FK
        int proveedor_id FK
        int agrupacion_id FK
        int unidades
        string tipo_mercancia
        decimal valor_declarado
        string estado_actual
        int dias_transito_estimado
        date fecha_entrega_estimada
        datetime created_at
        datetime updated_at
    }
    
    HISTORIAL_TRACKING {
        int id PK
        int orden_id FK
        string estado
        datetime fecha_registro
        text observaciones
        string usuario
    }
    
    CONFIG_TRANSITO {
        int id PK
        string estado_codigo UK
        int dias_estimados
    }
```

---

## 7. CONCLUSIONES

La normalización aplicada a la base de datos de **TrackOC** arrojó los siguientes beneficios técnicos clave para el sistema:

1. **Integridad de Datos**: Al delegar la información repetitiva de tiendas y proveedores a tablas satélite independientes conectadas por llaves foráneas, se erradicó la redundancia.
2. **Eficiencia en Consultas**: El modelo en 3NF optimiza el espacio de almacenamiento físico en disco y mejora drásticamente los tiempos de lectura para reportes e indicadores del Cuadro General.
3. **Escalabilidad del Negocio**: Si en el futuro se requiere registrar datos adicionales de las tiendas (por ejemplo, teléfono, gerente) o de los proveedores (correo de contacto, NIT), solo se debe modificar la tabla respectiva una sola vez, sin alterar la lógica de las transacciones ni poblar registros históricos redundantes.
