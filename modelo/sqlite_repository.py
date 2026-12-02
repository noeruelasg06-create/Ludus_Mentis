import os
import sqlite3
from pathlib import Path


class SQLiteRepository:
    def __init__(self, conexion, partida_id):
        self.conexion = conexion
        self.partida_id = partida_id
        self.combate_id = None

    @classmethod
    def desde_entorno(cls, habitacion="sala"):
        raiz_proyecto = Path(__file__).resolve().parent.parent
        ruta_configurada = os.getenv("LUDUS_SQLITE_PATH")
        ruta_db = (
            Path(ruta_configurada).expanduser()
            if ruta_configurada
            else raiz_proyecto / "base_datos" / "ludus_mentis.db"
        )
        if str(ruta_db) != ":memory:" and not ruta_db.is_absolute():
            ruta_db = raiz_proyecto / ruta_db
        if str(ruta_db) != ":memory:":
            ruta_db.parent.mkdir(parents=True, exist_ok=True)

        try:
            conexion = sqlite3.connect(str(ruta_db))
            conexion.execute("PRAGMA foreign_keys = ON")
            schema = raiz_proyecto / "base_datos" / "schema.sql"
            conexion.executescript(schema.read_text(encoding="utf-8"))
            repositorio = cls(conexion, None)
            repositorio.partida_id, repositorio.habitacion_actual = (
                repositorio._cargar_o_crear_partida(habitacion)
            )
        except (OSError, sqlite3.Error) as error:
            if "conexion" in locals():
                conexion.close()
            raise RuntimeError(
                f"No se pudo inicializar la base SQLite en '{ruta_db}': {error}"
            ) from error
        return repositorio

    def _cargar_o_crear_partida(self, habitacion):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO jugadores (nombre) VALUES (?)",
                ("Jugador",),
            )
            cursor.execute(
                "SELECT id FROM jugadores WHERE nombre = ?",
                ("Jugador",),
            )
            jugador_id = cursor.fetchone()[0]
            cursor.execute(
                "SELECT p.id, h.codigo FROM partidas p "
                "JOIN habitaciones h ON h.id = p.habitacion_id "
                "WHERE p.jugador_id = ? AND p.estado = 'en_curso' "
                "ORDER BY p.id DESC LIMIT 1",
                (jugador_id,),
            )
            partida_existente = cursor.fetchone()
            if partida_existente:
                self.conexion.commit()
                return partida_existente[0], partida_existente[1]
            cursor.execute("SELECT id FROM habitaciones WHERE codigo = ?", (habitacion,))
            fila_habitacion = cursor.fetchone()
            if fila_habitacion is None:
                raise RuntimeError(f"No existe la habitación '{habitacion}' en SQLite.")
            cursor.execute(
                "INSERT INTO partidas (jugador_id, habitacion_id) VALUES (?, ?)",
                (jugador_id, fila_habitacion[0]),
            )
            partida_id = cursor.lastrowid
            self.conexion.commit()
            return partida_id, habitacion
        except Exception:
            self.conexion.rollback()
            raise

    def listar_enemigos(self):
        cursor = self.conexion.cursor()
        cursor.execute(
            "SELECT codigo, nombre, personalidad, saludo "
            "FROM enemigos ORDER BY id"
        )
        return [
            {
                "codigo": fila[0],
                "nombre": fila[1],
                "personalidad": fila[2],
                "saludo": fila[3],
            }
            for fila in cursor.fetchall()
        ]

    def obtener_enemigo(self, codigo):
        cursor = self.conexion.cursor()
        cursor.execute(
            "SELECT codigo, nombre, personalidad, saludo "
            "FROM enemigos WHERE codigo = ?",
            (codigo,),
        )
        fila = cursor.fetchone()
        if fila is None:
            raise RuntimeError(f"No existe el enemigo '{codigo}' en SQLite.")
        return {
            "codigo": fila[0],
            "nombre": fila[1],
            "personalidad": fila[2],
            "saludo": fila[3],
        }

    def obtener_estado_enemigo(self, codigo, confianza_inicial, miedo_inicial):
        try:
            cursor = self.conexion.cursor()
            cursor.execute("SELECT id FROM enemigos WHERE codigo = ?", (codigo,))
            fila_enemigo = cursor.fetchone()
            if fila_enemigo is None:
                raise RuntimeError(f"No existe el enemigo '{codigo}' en SQLite.")
            enemigo_id = fila_enemigo[0]
            cursor.execute(
                "INSERT OR IGNORE INTO estado_enemigo "
                "(partida_id, enemigo_id, confianza, miedo) VALUES (?, ?, ?, ?)",
                (self.partida_id, enemigo_id, confianza_inicial, miedo_inicial),
            )
            cursor.execute(
                "SELECT id, confianza, miedo, emocion FROM estado_enemigo "
                "WHERE partida_id = ? AND enemigo_id = ?",
                (self.partida_id, enemigo_id),
            )
            fila = cursor.fetchone()
            self.conexion.commit()
            return {
                "id": fila[0],
                "confianza": fila[1],
                "miedo": fila[2],
                "emocion": fila[3],
            }
        except Exception:
            self.conexion.rollback()
            raise

    def iniciar_conversacion(self, estado_enemigo_id):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "INSERT INTO conversaciones (estado_enemigo_id) VALUES (?)",
                (estado_enemigo_id,),
            )
            conversacion_id = cursor.lastrowid
            self.conexion.commit()
            return conversacion_id
        except Exception:
            self.conexion.rollback()
            raise

    def guardar_turno(
        self,
        conversacion_id,
        mensaje_jugador,
        respuesta_enemigo,
        emocion,
        delta_confianza,
        delta_miedo,
        confianza,
        miedo,
    ):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "SELECT estado_enemigo_id FROM conversaciones WHERE id = ?",
                (conversacion_id,),
            )
            fila = cursor.fetchone()
            if fila is None:
                raise RuntimeError(f"No existe la conversación {conversacion_id}.")
            cursor.execute(
                "INSERT INTO mensajes "
                "(conversacion_id, emisor, contenido) VALUES (?, 'jugador', ?)",
                (conversacion_id, mensaje_jugador),
            )
            cursor.execute(
                "INSERT INTO mensajes "
                "(conversacion_id, emisor, contenido, emocion, "
                "delta_confianza, delta_miedo) "
                "VALUES (?, 'enemigo', ?, ?, ?, ?)",
                (
                    conversacion_id,
                    respuesta_enemigo,
                    emocion,
                    delta_confianza,
                    delta_miedo,
                ),
            )
            cursor.execute(
                "UPDATE conversaciones SET turnos = turnos + 1 WHERE id = ?",
                (conversacion_id,),
            )
            cursor.execute(
                "UPDATE estado_enemigo SET confianza = ?, miedo = ?, emocion = ?, "
                "actualizado_en = CURRENT_TIMESTAMP WHERE id = ?",
                (confianza, miedo, emocion, fila[0]),
            )
            self.conexion.commit()
        except Exception:
            self.conexion.rollback()
            raise

    def finalizar_conversacion(self, conversacion_id, resultado):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "UPDATE conversaciones SET resultado = ?, "
                "finalizada_en = CURRENT_TIMESTAMP "
                "WHERE id = ? AND resultado = 'en_curso'",
                (resultado, conversacion_id),
            )
            self.conexion.commit()
        except Exception:
            self.conexion.rollback()
            raise

    def actualizar_habitacion(self, codigo):
        try:
            cursor = self.conexion.cursor()
            cursor.execute("SELECT id FROM habitaciones WHERE codigo = ?", (codigo,))
            fila = cursor.fetchone()
            if fila is None:
                raise RuntimeError(f"No existe la habitación '{codigo}' en SQLite.")
            cursor.execute(
                "UPDATE partidas SET habitacion_id = ?, "
                "actualizada_en = CURRENT_TIMESTAMP WHERE id = ?",
                (fila[0], self.partida_id),
            )
            self.conexion.commit()
        except Exception:
            self.conexion.rollback()
            raise

    def iniciar_combate(self, codigo_enemigo, dificultad):
        estado = self.obtener_estado_enemigo(codigo_enemigo, 15, 10)
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "INSERT INTO combates (estado_enemigo_id, dificultad) VALUES (?, ?)",
                (estado["id"], dificultad),
            )
            self.combate_id = cursor.lastrowid
            self.conexion.commit()
            return self.combate_id
        except Exception:
            self.conexion.rollback()
            raise

    def actualizar_dificultad_combate(self, dificultad):
        if self.combate_id is None:
            return
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "UPDATE combates SET dificultad = ? "
                "WHERE id = ? AND resultado = 'en_curso'",
                (dificultad, self.combate_id),
            )
            self.conexion.commit()
        except Exception:
            self.conexion.rollback()
            raise

    def finalizar_combate(self, resultado, salud_jugador, salud_enemigo):
        if self.combate_id is None:
            return
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "UPDATE combates SET resultado = ?, salud_jugador = ?, "
                "salud_enemigo = ?, finalizado_en = CURRENT_TIMESTAMP "
                "WHERE id = ? AND resultado = 'en_curso'",
                (
                    resultado,
                    max(0, salud_jugador),
                    max(0, salud_enemigo),
                    self.combate_id,
                ),
            )
            self.conexion.commit()
            self.combate_id = None
        except Exception:
            self.conexion.rollback()
            raise

    def cerrar(self):
        cursor = self.conexion.cursor()
        cursor.execute(
            "UPDATE partidas SET estado = 'terminada', "
            "actualizada_en = CURRENT_TIMESTAMP WHERE id = ?",
            (self.partida_id,),
        )
        self.conexion.commit()
        self.conexion.close()
