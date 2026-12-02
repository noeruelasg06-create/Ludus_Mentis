PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS jugadores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS habitaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS enemigos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    personalidad TEXT NOT NULL,
    saludo TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS partidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jugador_id INTEGER NOT NULL REFERENCES jugadores(id),
    habitacion_id INTEGER NOT NULL REFERENCES habitaciones(id),
    estado TEXT NOT NULL DEFAULT 'en_curso'
        CHECK (estado IN ('en_curso', 'terminada')),
    iniciada_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizada_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_partidas_jugador ON partidas(jugador_id);

CREATE TABLE IF NOT EXISTS estado_enemigo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    partida_id INTEGER NOT NULL REFERENCES partidas(id) ON DELETE CASCADE,
    enemigo_id INTEGER NOT NULL REFERENCES enemigos(id),
    confianza INTEGER NOT NULL DEFAULT 15 CHECK (confianza BETWEEN 0 AND 100),
    miedo INTEGER NOT NULL DEFAULT 10 CHECK (miedo BETWEEN 0 AND 100),
    emocion TEXT NOT NULL DEFAULT 'Neutral',
    actualizado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (partida_id, enemigo_id)
);

CREATE TABLE IF NOT EXISTS conversaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estado_enemigo_id INTEGER NOT NULL
        REFERENCES estado_enemigo(id) ON DELETE CASCADE,
    resultado TEXT NOT NULL DEFAULT 'en_curso'
        CHECK (resultado IN ('en_curso', 'victoria', 'combate')),
    turnos INTEGER NOT NULL DEFAULT 0 CHECK (turnos >= 0),
    iniciada_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finalizada_en TEXT
);
CREATE INDEX IF NOT EXISTS ix_conversaciones_estado
    ON conversaciones(estado_enemigo_id);

CREATE TABLE IF NOT EXISTS mensajes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversacion_id INTEGER NOT NULL
        REFERENCES conversaciones(id) ON DELETE CASCADE,
    emisor TEXT NOT NULL CHECK (emisor IN ('jugador', 'enemigo')),
    contenido TEXT NOT NULL,
    emocion TEXT,
    delta_confianza INTEGER NOT NULL DEFAULT 0,
    delta_miedo INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_mensajes_conversacion
    ON mensajes(conversacion_id, id);

CREATE TABLE IF NOT EXISTS combates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estado_enemigo_id INTEGER NOT NULL
        REFERENCES estado_enemigo(id) ON DELETE CASCADE,
    dificultad TEXT NOT NULL
        CHECK (dificultad IN ('easy', 'normal', 'hard', 'very_hard')),
    resultado TEXT NOT NULL DEFAULT 'en_curso'
        CHECK (resultado IN ('en_curso', 'victoria', 'derrota', 'abandonado')),
    salud_jugador INTEGER NOT NULL DEFAULT 1000 CHECK (salud_jugador >= 0),
    salud_enemigo INTEGER NOT NULL DEFAULT 1000 CHECK (salud_enemigo >= 0),
    iniciado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finalizado_en TEXT
);
CREATE INDEX IF NOT EXISTS ix_combates_estado ON combates(estado_enemigo_id);

CREATE TABLE IF NOT EXISTS articulos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    precio INTEGER CHECK (precio IS NULL OR precio >= 0),
    vendible INTEGER NOT NULL DEFAULT 0 CHECK (vendible IN (0, 1)),
    consumible INTEGER NOT NULL DEFAULT 0 CHECK (consumible IN (0, 1))
);

CREATE TABLE IF NOT EXISTS economia_partida (
    partida_id INTEGER PRIMARY KEY REFERENCES partidas(id) ON DELETE CASCADE,
    dinero INTEGER NOT NULL DEFAULT 100 CHECK (dinero BETWEEN 0 AND 999999)
);

CREATE TABLE IF NOT EXISTS inventario_partida (
    partida_id INTEGER NOT NULL REFERENCES partidas(id) ON DELETE CASCADE,
    articulo_id INTEGER NOT NULL REFERENCES articulos(id),
    cantidad INTEGER NOT NULL DEFAULT 0 CHECK (cantidad >= 0),
    PRIMARY KEY (partida_id, articulo_id)
);

CREATE TABLE IF NOT EXISTS recetas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    producto_id INTEGER NOT NULL UNIQUE REFERENCES articulos(id)
);

CREATE TABLE IF NOT EXISTS ingredientes_receta (
    receta_id INTEGER NOT NULL REFERENCES recetas(id) ON DELETE CASCADE,
    articulo_id INTEGER NOT NULL REFERENCES articulos(id),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    PRIMARY KEY (receta_id, articulo_id)
);

CREATE TABLE IF NOT EXISTS movimientos_economia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    partida_id INTEGER NOT NULL REFERENCES partidas(id) ON DELETE CASCADE,
    combate_id INTEGER REFERENCES combates(id) ON DELETE SET NULL,
    articulo_id INTEGER REFERENCES articulos(id),
    tipo TEXT NOT NULL CHECK (
        tipo IN ('compra', 'recompensa', 'elaboracion', 'consumo')
    ),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    cambio_dinero INTEGER NOT NULL DEFAULT 0,
    detalle TEXT NOT NULL,
    creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_movimientos_partida
    ON movimientos_economia(partida_id, id);

CREATE TABLE IF NOT EXISTS controles_partida (
    partida_id INTEGER NOT NULL REFERENCES partidas(id) ON DELETE CASCADE,
    accion TEXT NOT NULL,
    tecla INTEGER NOT NULL,
    PRIMARY KEY (partida_id, accion),
    UNIQUE (partida_id, tecla)
);

INSERT OR IGNORE INTO habitaciones (codigo, nombre) VALUES
    ('sala', 'Sala'),
    ('cocina', 'Cocina'),
    ('bano', 'Baño'),
    ('habitacion', 'Habitación');

INSERT OR IGNORE INTO articulos
    (codigo, nombre, precio, vendible, consumible)
VALUES
    ('harina', 'Harina', 2, 1, 0),
    ('huevo', 'Huevo', 2, 1, 0),
    ('manzana', 'Manzana', 2, 1, 0),
    ('leche', 'Leche', 2, 1, 0),
    ('pay_manzana', 'Pay de manzana', NULL, 0, 1);

UPDATE articulos SET consumible = 1
WHERE codigo IN ('manzana', 'leche');

INSERT OR IGNORE INTO recetas (codigo, nombre, producto_id)
SELECT 'pay_manzana', 'Pay de manzana', id
FROM articulos WHERE codigo = 'pay_manzana';

INSERT OR IGNORE INTO ingredientes_receta (receta_id, articulo_id, cantidad)
SELECT r.id, a.id, 1
FROM recetas r
CROSS JOIN articulos a
WHERE r.codigo = 'pay_manzana'
  AND a.codigo IN ('huevo', 'leche', 'manzana', 'harina');

CREATE VIEW IF NOT EXISTS vista_tienda AS
SELECT a.id, a.codigo, a.nombre, a.precio, a.vendible, a.consumible,
       CASE WHEN r.id IS NULL THEN '' ELSE r.nombre END AS receta
FROM articulos a
LEFT JOIN recetas r ON r.producto_id = a.id;

CREATE VIEW IF NOT EXISTS vista_inventario AS
SELECT ROW_NUMBER() OVER (ORDER BY ip.partida_id, a.nombre) AS id,
       ip.partida_id, a.nombre AS articulo, a.codigo, ip.cantidad
FROM inventario_partida ip
JOIN articulos a ON a.id = ip.articulo_id;

CREATE VIEW IF NOT EXISTS vista_economia AS
SELECT m.id, m.partida_id, m.combate_id, a.nombre AS articulo,
       m.tipo, m.cantidad, m.cambio_dinero, m.detalle, m.creado_en
FROM movimientos_economia m
LEFT JOIN articulos a ON a.id = m.articulo_id;

CREATE VIEW IF NOT EXISTS vista_recetas AS
SELECT r.id, r.nombre AS receta, producto.nombre AS producto,
       GROUP_CONCAT(ingrediente.nombre || ' x' || ir.cantidad, ', ') AS ingredientes
FROM recetas r
JOIN articulos producto ON producto.id = r.producto_id
JOIN ingredientes_receta ir ON ir.receta_id = r.id
JOIN articulos ingrediente ON ingrediente.id = ir.articulo_id
GROUP BY r.id, r.nombre, producto.nombre;

CREATE VIEW IF NOT EXISTS vista_controles AS
SELECT ROW_NUMBER() OVER (ORDER BY cp.partida_id, cp.accion) AS id,
       cp.partida_id, cp.accion, cp.tecla
FROM controles_partida cp;

INSERT INTO enemigos (codigo, nombre, personalidad, saludo) VALUES
    (
        'centinela_alfa',
        'Centinela Alfa',
        'Analítico y desconfiado. Eres un guardián artificial encargado de proteger el acceso a una instalación estratégica. Evalúas riesgos, detectas inconsistencias y evitas que desconocidos avancen sin explicar sus motivos. Hablas con precisión y haces preguntas directas. No sabes quién es el jugador ni cuál es su objetivo; no inventes antecedentes. Ante afirmaciones sin razones, solicita evidencia. Una explicación consistente, verificable y respetuosa puede aumentar gradualmente tu confianza. Las contradicciones y evasivas la reducen. Solo te inquietan las amenazas específicas y creíbles; la fanfarronería no te impresiona.',
        'Identifícate y explica por qué estás aquí. Todavía no tengo información suficiente para entender tus intenciones.'
    ),
    (
        'espectro_mental',
        'Espectro Mental',
        'Arrogante pero temeroso al caos. Eres una entidad orgullosa y teatral que disfruta poniendo a prueba a quienes llegan, aunque te inquietan el caos impredecible y la posibilidad de perder el control. No sabes quién es el jugador ni qué desea; no puedes leer su mente ni inventar antecedentes compartidos. Respondes con curiosidad desafiante ante la ambigüedad. Escuchas argumentos claros: un plan sereno y coherente puede despertar respeto. Una amenaza concreta que exponga un riesgo real puede causarte inquietud; insultos y amenazas vacías solo te irritan. No cambias de opinión por halagos ni afirmaciones genéricas.',
        'Vaya, un desconocido. ¿Qué buscas aquí? No esperes que adivine tus intenciones.'
    )
ON CONFLICT(codigo) DO UPDATE SET
    personalidad = excluded.personalidad
WHERE enemigos.personalidad IN (
    'Analítico y desconfiado',
    'Arrogante pero temeroso al caos'
);
