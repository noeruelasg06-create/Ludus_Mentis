import os
import sqlite3
from pathlib import Path


class SQLiteRepository:
    TABLAS_CONSULTABLES = {
        "partidas": (
            "Partidas",
            ("jugador_id", "habitacion_id", "estado"),
        ),
        "conversaciones": (
            "Conversaciones",
            ("estado_enemigo_id", "resultado", "turnos"),
        ),
        "mensajes": (
            "Mensajes",
            (
                "conversacion_id",
                "emisor",
                "contenido",
                "emocion",
                "delta_confianza",
                "delta_miedo",
            ),
        ),
        "enemigos": (
            "Mentalidad de enemigos",
            ("personalidad",),
        ),
    }

    OPCIONES_ENUM = {
        ("partidas", "estado"): (
            ("en_curso", "En curso"),
            ("terminada", "Terminada"),
        ),
        ("conversaciones", "resultado"): (
            ("en_curso", "En curso"),
            ("victoria", "Victoria"),
            ("combate", "Combate"),
        ),
        ("mensajes", "emisor"): (
            ("jugador", "Jugador"),
            ("enemigo", "Enemigo"),
        ),
    }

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

    def listar_tablas_consulta(self):
        return [
            {"nombre": nombre, "etiqueta": etiqueta}
            for nombre, (etiqueta, _) in self.TABLAS_CONSULTABLES.items()
        ]

    def columnas_consulta(self, tabla):
        self._validar_tabla_consulta(tabla)
        cursor = self.conexion.execute(f"PRAGMA table_info({tabla})")
        columnas = []
        permitidas = set(self.TABLAS_CONSULTABLES[tabla][1])
        for fila in cursor.fetchall():
            columnas.append({
                "nombre": fila[1],
                "tipo": fila[2] or "TEXT",
                "obligatorio": bool(fila[3]),
                "default": fila[4],
                "es_id": bool(fila[5]),
                "editable": fila[1] in permitidas,
            })
        return columnas

    def consultar_tabla(self, tabla, limite=50, desplazamiento=0):
        self._validar_tabla_consulta(tabla)
        if not isinstance(limite, int) or not 1 <= limite <= 100:
            raise ValueError("El límite debe estar entre 1 y 100 registros.")
        if not isinstance(desplazamiento, int) or desplazamiento < 0:
            raise ValueError("El desplazamiento no puede ser negativo.")
        consultas = {
            "partidas": (
                "SELECT p.*, j.nombre AS _jugador, h.nombre AS _habitacion "
                "FROM partidas p JOIN jugadores j ON j.id = p.jugador_id "
                "JOIN habitaciones h ON h.id = p.habitacion_id "
            ),
            "conversaciones": (
                "SELECT c.*, ee.partida_id AS _partida, e.nombre AS _enemigo "
                "FROM conversaciones c "
                "JOIN estado_enemigo ee ON ee.id = c.estado_enemigo_id "
                "JOIN enemigos e ON e.id = ee.enemigo_id "
            ),
            "mensajes": (
                "SELECT m.*, c.id AS _conversacion, ee.partida_id AS _partida, "
                "e.nombre AS _enemigo FROM mensajes m "
                "JOIN conversaciones c ON c.id = m.conversacion_id "
                "JOIN estado_enemigo ee ON ee.id = c.estado_enemigo_id "
                "JOIN enemigos e ON e.id = ee.enemigo_id "
            ),
            "enemigos": (
                "SELECT e.*, e.nombre AS _nombre "
                "FROM enemigos e "
            ),
        }
        cursor = self.conexion.execute(
            consultas[tabla] + f"ORDER BY {tabla[0]}.id LIMIT ? OFFSET ?",
            (limite, desplazamiento),
        )
        nombres = [columna[0] for columna in cursor.description]
        registros = []
        for fila in cursor.fetchall():
            registro = dict(zip(nombres, fila))
            if tabla == "partidas":
                resumen = (
                    f"Partida #{registro['id']} · {registro['_jugador']} · "
                    f"{registro['_habitacion']} · {registro['estado']}"
                )
            elif tabla == "conversaciones":
                resumen = (
                    f"Conversación #{registro['id']} · Partida "
                    f"#{registro['_partida']} · {registro['_enemigo']} · "
                    f"{registro['resultado']}"
                )
            elif tabla == "mensajes":
                resumen = (
                    f"Conversación #{registro['_conversacion']} · "
                    f"{registro['_enemigo']} · {registro['emisor']}: "
                    f"{registro['contenido']}"
                )
            else:
                resumen = (
                    f"{registro['nombre']} · Mentalidad: "
                    f"{registro['personalidad']}"
                )
            registro["_resumen"] = resumen
            registros.append(registro)
        return registros

    def opciones_consulta(self, tabla, columna):
        self._validar_tabla_consulta(tabla)
        if columna not in self.TABLAS_CONSULTABLES[tabla][1]:
            raise ValueError(f"El campo '{columna}' no está disponible.")
        enum = self.OPCIONES_ENUM.get((tabla, columna))
        if enum is not None:
            return [
                {"valor": valor, "etiqueta": etiqueta}
                for valor, etiqueta in enum
            ]

        consultas = {
            ("partidas", "jugador_id"): (
                "SELECT id, nombre FROM jugadores ORDER BY nombre"
            ),
            ("partidas", "habitacion_id"): (
                "SELECT id, nombre FROM habitaciones ORDER BY nombre"
            ),
            ("conversaciones", "estado_enemigo_id"): (
                "SELECT ee.id, 'Partida ' || ee.partida_id || ' · ' || e.nombre "
                "FROM estado_enemigo ee JOIN enemigos e ON e.id = ee.enemigo_id "
                "ORDER BY ee.partida_id, e.nombre"
            ),
            ("mensajes", "conversacion_id"): (
                "SELECT c.id, 'Conversación ' || c.id || ' · Partida ' || "
                "ee.partida_id || ' · ' || e.nombre "
                "FROM conversaciones c "
                "JOIN estado_enemigo ee ON ee.id = c.estado_enemigo_id "
                "JOIN enemigos e ON e.id = ee.enemigo_id "
                "ORDER BY c.id DESC"
            ),
        }
        consulta = consultas.get((tabla, columna))
        if consulta is None:
            return []
        return [
            {"valor": fila[0], "etiqueta": fila[1]}
            for fila in self.conexion.execute(consulta).fetchall()
        ]

    def insertar_registro_consulta(self, tabla, valores):
        self._validar_tabla_consulta(tabla)
        if tabla == "enemigos":
            raise ValueError("Desde Consultas solo se puede editar la mentalidad.")
        columnas = self._validar_valores_consulta(tabla, valores)
        normalizados = self._normalizar_valores_consulta(valores, columnas, True)
        nombres = list(normalizados)
        try:
            if nombres:
                marcadores = ", ".join("?" for _ in nombres)
                lista_columnas = ", ".join(nombres)
                cursor = self.conexion.execute(
                    f"INSERT INTO {tabla} ({lista_columnas}) "
                    f"VALUES ({marcadores})",
                    tuple(normalizados[nombre] for nombre in nombres),
                )
            else:
                cursor = self.conexion.execute(f"INSERT INTO {tabla} DEFAULT VALUES")
            self.conexion.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError as error:
            self.conexion.rollback()
            raise ValueError(self._mensaje_integridad(error)) from error
        except sqlite3.Error:
            self.conexion.rollback()
            raise

    def actualizar_registro_consulta(self, tabla, registro_id, valores):
        self._validar_tabla_consulta(tabla)
        columnas = self._validar_valores_consulta(tabla, valores)
        normalizados = self._normalizar_valores_consulta(valores, columnas, False)
        if not normalizados:
            raise ValueError("No hay campos válidos para actualizar.")
        asignaciones = ", ".join(f"{nombre} = ?" for nombre in normalizados)
        try:
            cursor = self.conexion.execute(
                f"UPDATE {tabla} SET {asignaciones} WHERE id = ?",
                (*normalizados.values(), registro_id),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"No existe el registro {registro_id} en {tabla}.")
            self.conexion.commit()
        except sqlite3.IntegrityError as error:
            self.conexion.rollback()
            raise ValueError(self._mensaje_integridad(error)) from error
        except (sqlite3.Error, ValueError):
            self.conexion.rollback()
            raise

    def eliminar_registro_consulta(self, tabla, registro_id):
        self._validar_tabla_consulta(tabla)
        if tabla == "enemigos":
            raise ValueError("No se pueden eliminar enemigos desde Consultas.")
        if tabla == "partidas" and registro_id == self.partida_id:
            raise ValueError("No se puede eliminar la partida activa del juego.")
        try:
            cursor = self.conexion.execute(
                f"DELETE FROM {tabla} WHERE id = ?", (registro_id,)
            )
            if cursor.rowcount == 0:
                raise ValueError(f"No existe el registro {registro_id} en {tabla}.")
            self.conexion.commit()
        except sqlite3.IntegrityError as error:
            self.conexion.rollback()
            raise ValueError(self._mensaje_integridad(error)) from error
        except (sqlite3.Error, ValueError):
            self.conexion.rollback()
            raise

    def _validar_tabla_consulta(self, tabla):
        if tabla not in self.TABLAS_CONSULTABLES:
            raise ValueError("La tabla seleccionada no está disponible.")

    def _validar_valores_consulta(self, tabla, valores):
        self._validar_tabla_consulta(tabla)
        if not isinstance(valores, dict):
            raise ValueError("Los datos deben enviarse como campos y valores.")
        columnas_permitidas = set(self.TABLAS_CONSULTABLES[tabla][1])
        columnas_recibidas = set(valores)
        if not columnas_recibidas <= columnas_permitidas:
            raise ValueError("Hay campos no editables o desconocidos.")
        columnas = {
            columna["nombre"]: columna
            for columna in self.columnas_consulta(tabla)
        }
        return {nombre: columnas[nombre] for nombre in valores}

    def _normalizar_valores_consulta(self, valores, columnas, insertar):
        normalizados = {}
        for nombre, valor in valores.items():
            info = columnas[nombre]
            if insertar and valor == "" and info["default"] is not None:
                continue
            if isinstance(valor, str):
                valor = valor.strip()
            if valor == "":
                if insertar and not info["obligatorio"]:
                    valor = None
                elif not info["obligatorio"]:
                    valor = None
                else:
                    raise ValueError(f"El campo '{nombre}' no puede quedar vacío.")
            if valor is not None and len(str(valor)) > 10000:
                raise ValueError(f"El campo '{nombre}' supera el límite de 10000 caracteres.")
            tipo = info["tipo"].upper()
            if valor is not None and "INT" in tipo:
                try:
                    valor = int(valor)
                except (TypeError, ValueError) as error:
                    raise ValueError(f"El campo '{nombre}' debe ser un número entero.") from error
            elif valor is not None and any(tipo.startswith(prefijo) for prefijo in ("REAL", "FLOAT", "DOUBLE")):
                try:
                    valor = float(valor)
                except (TypeError, ValueError) as error:
                    raise ValueError(f"El campo '{nombre}' debe ser un número.") from error
            normalizados[nombre] = valor
        return normalizados

    @staticmethod
    def _mensaje_integridad(error):
        mensaje = str(error)
        if "FOREIGN KEY" in mensaje:
            return "La referencia seleccionada no existe o sigue siendo utilizada."
        if "UNIQUE" in mensaje:
            return "Ya existe un registro con ese valor único."
        if "CHECK" in mensaje:
            return "El valor no cumple las reglas permitidas por la base de datos."
        if "NOT NULL" in mensaje:
            return "Falta completar un campo obligatorio."
        return f"No se pudo guardar el registro: {mensaje}"

    def cerrar(self):
        cursor = self.conexion.cursor()
        cursor.execute(
            "UPDATE partidas SET estado = 'terminada', "
            "actualizada_en = CURRENT_TIMESTAMP WHERE id = ?",
            (self.partida_id,),
        )
        self.conexion.commit()
        self.conexion.close()
