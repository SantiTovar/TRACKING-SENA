

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Catálogo de tiendas físicas destino
CREATE TABLE IF NOT EXISTS tienda (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(20)  NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    ciudad          VARCHAR(100) NOT NULL,
    direccion       VARCHAR(255),
    activa          BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Catálogo de proveedores / CEDI origen
CREATE TABLE IF NOT EXISTS proveedor (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(20)  NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    pais             VARCHAR(100) NOT NULL,
    activo          BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Estados logísticos permitidos
CREATE TABLE IF NOT EXISTS estado_logistico (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(40)  NOT NULL UNIQUE,
    nombre          VARCHAR(120) NOT NULL,
    orden_secuencial SMALLINT     NOT NULL UNIQUE,
    descripcion     TEXT
);

INSERT INTO estado_logistico (codigo, nombre, orden_secuencial, descripcion) VALUES
    ('CREACION',                  'Creación de OC',              1, 'Registro inicial de la orden de compra'),
    ('CEDI_ORIGEN',               'Proceso en CEDI Origen',      2, 'Recepción, preparación y despacho del proveedor'),
    ('TRANSPORTE_INTERNACIONAL',  'Transporte Internacional',    3, 'Tránsito hacia el país de destino'),
    ('TRANSPORTE_CEDI_NACIONAL',  'Transporte a CEDI Nacional', 4, 'Aduana/puerto y traslado al CEDI principal'),
    ('PROCESAMIENTO_CEDI',        'Procesamiento CEDI Nacional', 5, 'Recepción, procesamiento y preparación de salida'),
    ('TRANSPORTE_FINAL',          'Transporte Final (Última Milla)', 6, 'Entrega en tienda física destino')
ON CONFLICT (codigo) DO NOTHING;

-- Órdenes de compra
CREATE TABLE IF NOT EXISTS agrupacion (
    id              SERIAL PRIMARY KEY,
    codigo          VARCHAR(30)  NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    descripcion     TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS orden_compra (
    id                  SERIAL PRIMARY KEY,
    numero_oc           VARCHAR(30)  NOT NULL UNIQUE,
    fecha_creacion      DATE         NOT NULL DEFAULT CURRENT_DATE,
    tienda_id           INTEGER      NOT NULL REFERENCES tienda(id),
    proveedor_id        INTEGER      NOT NULL REFERENCES proveedor(id),
    agrupacion_id       INTEGER      REFERENCES agrupacion(id),
    unidades            INTEGER      DEFAULT 0,
    tipo_mercancia      VARCHAR(150),
    valor_declarado     NUMERIC(14, 2),
    estado_actual       VARCHAR(40)  NOT NULL DEFAULT 'CREACION'
        REFERENCES estado_logistico(codigo),
    dias_transito_estimado INTEGER,
    fecha_entrega_estimada DATE,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orden_compra_numero ON orden_compra(numero_oc);
CREATE INDEX IF NOT EXISTS idx_orden_compra_estado ON orden_compra(estado_actual);

-- Historial de tracking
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

-- Configuración de días de tránsito por hito 
CREATE TABLE IF NOT EXISTS config_transito (
    id              SERIAL PRIMARY KEY,
    estado_codigo   VARCHAR(40)  NOT NULL UNIQUE REFERENCES estado_logistico(codigo),
    dias_estimados  INTEGER      NOT NULL DEFAULT 1
);

INSERT INTO config_transito (estado_codigo, dias_estimados) VALUES
    ('CREACION', 1),
    ('CEDI_ORIGEN', 3),
    ('TRANSPORTE_INTERNACIONAL', 14),
    ('TRANSPORTE_CEDI_NACIONAL', 5),
    ('PROCESAMIENTO_CEDI', 4),
    ('TRANSPORTE_FINAL', 2)
ON CONFLICT (estado_codigo) DO NOTHING;

-- Datos semilla de demostración
INSERT INTO tienda (codigo, nombre, ciudad, direccion) VALUES
    ('T001', 'Tienda Centro Bogotá',   'Bogotá',   'Calle 72 # 10-20'),
    ('T002', 'Tienda Medellín Norte',  'Medellín', 'Av. El Poblado # 5-40'),
    ('T003', 'Tienda Cali Sur',        'Cali',     'Carrera 100 # 15-30')
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO proveedor (codigo, nombre, pais) VALUES
    ('P001', 'Global Supply Co.',     'China'),
    ('P002', 'Euro Logistics GmbH',   'Alemania'),
    ('P003', 'Andes Trading S.A.',    'Colombia')
ON CONFLICT (codigo) DO NOTHING;

-- Usuarios con acceso al panel administrador y al cuadro general.
-- Tabla de infraestructura (autenticación), no de negocio: no tiene FK hacia
-- ni desde las tablas anteriores. El usuario inicial se siembra por código
-- (app/seed.py::seed_admin_user) a partir de ADMIN_USERNAME/ADMIN_PASSWORD
-- en .env, con la contraseña ya hasheada (bcrypt) — nunca en texto plano.
CREATE TABLE IF NOT EXISTS usuario (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    nombre_completo VARCHAR(150) NOT NULL,
    password_hash   VARCHAR(100) NOT NULL,
    activo          BOOLEAN      NOT NULL DEFAULT TRUE,
    -- administrador: opera todo. usuario: solo consulta.
    rol             VARCHAR(20)  NOT NULL DEFAULT 'administrador'
        CONSTRAINT ck_usuario_rol CHECK (rol IN ('administrador', 'usuario')),
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Cuentas del servicio web de registro e inicio de sesión (/api/acceso).
-- Están separadas de "usuario" a propósito: quien se registra por la API
-- pública no obtiene acceso al panel administrador.
CREATE TABLE IF NOT EXISTS cuenta_servicio (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    password_hash   VARCHAR(100) NOT NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
