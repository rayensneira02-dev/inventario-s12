BEGIN;

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL CHECK (btrim(nombre) <> ''),
    correo VARCHAR(254) NOT NULL UNIQUE CHECK (correo = lower(correo)),
    password_hash TEXT NOT NULL,
    rol VARCHAR(10) NOT NULL CHECK (rol IN ('admin', 'usuario')),
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS productos (
    id_producto BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo VARCHAR(40) NOT NULL UNIQUE CHECK (btrim(codigo) <> ''),
    nombre VARCHAR(120) NOT NULL CHECK (btrim(nombre) <> ''),
    stock INTEGER NOT NULL CHECK (stock >= 0),
    precio NUMERIC(12, 2) NOT NULL CHECK (precio BETWEEN 0 AND 9999999999.99),
    creado_por BIGINT NOT NULL REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS productos_creado_por_idx ON productos (creado_por);

COMMIT;
