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

INSERT OR IGNORE INTO habitaciones (codigo, nombre) VALUES
    ('sala', 'Sala'),
    ('cocina', 'Cocina'),
    ('bano', 'Baño'),
    ('habitacion', 'Habitación');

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
