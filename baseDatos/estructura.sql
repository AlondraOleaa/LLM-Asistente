-- Activar las relaciones entre tablas
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS salones (
    id_salon INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    capacidad INTEGER NOT NULL 
        CHECK (capacidad > 0),
    ubicacion TEXT NOT NULL,
    equipamiento TEXT,
    activo INTEGER NOT NULL DEFAULT 1
        CHECK (activo IN (0, 1)) --significado: 1 = activo, 0 = inactivo
);

CREATE TABLE IF NOT EXISTS eventos (
    id_evento INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    descripcion TEXT,
    responsable TEXT NOT NULL,
    cantidad_asistentes INTEGER NOT NULL
        CHECK (cantidad_asistentes > 0),
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'confirmado', 'cancelado')),
    fecha_creacion TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reservaciones (
    id_reservacion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_evento INTEGER NOT NULL UNIQUE, -- Un evento solo puede tener una reservación
    id_salon INTEGER NOT NULL,
    fecha_inicio TEXT NOT NULL,
    fecha_fin TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'activa'
        CHECK (estado IN ('activa', 'cancelada')),
    fecha_creacion TEXT NOT NULL,

    FOREIGN KEY (id_evento) REFERENCES eventos(id_evento),

    FOREIGN KEY (id_salon) REFERENCES salones(id_salon),

    CHECK (fecha_fin > fecha_inicio)
);

-- indices para mejorar la eficiencia de las consultas
CREATE INDEX IF NOT EXISTS idx_reservaciones_salon
ON reservaciones(id_salon);

CREATE INDEX IF NOT EXISTS idx_reservaciones_fechas
ON reservaciones(fecha_inicio, fecha_fin);

CREATE INDEX IF NOT EXISTS idx_eventos_estado
ON eventos(estado);
