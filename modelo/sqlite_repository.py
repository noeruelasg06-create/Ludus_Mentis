import os
import sqlite3
from pathlib import Path

import pygame

from recursos.constantes import (
    COMBATE_RECOMPENSA_VICTORIA,
    CONTROLES_PREDETERMINADOS,
    ETIQUETAS_CONTROLES,
)


class SQLiteRepository:
    RECOMPENSA_VICTORIA = COMBATE_RECOMPENSA_VICTORIA
    TABLAS_SOLO_LECTURA = {
        "combates",
        "tienda",
        "inventario",
        "economia",
        "recetas",
        "controles",
    }
    TABLAS_CONSULTABLES = {
        "partidas": (
            "Partidas",
            ("jugador_id", "habitacion_id", "estado"),
        ),
        "combates": ("Combates", ()),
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
        "tienda": ("Tienda y artículos", ()),
        "inventario": ("Inventario", ()),
        "economia": ("Movimientos y recompensas", ()),
        "recetas": ("Recetas", ()),
        "controles": ("Teclas asignadas", ()),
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
                self._inicializar_datos_partida(partida_existente[0])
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
            self._inicializar_datos_partida(partida_id)
            self.conexion.commit()
            return partida_id, habitacion
        except Exception:
            self.conexion.rollback()
            raise

    def _inicializar_datos_partida(self, partida_id):
        cursor = self.conexion.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO economia_partida (partida_id) VALUES (?)",
            (partida_id,),
        )
        cursor.execute(
            "INSERT OR IGNORE INTO inventario_partida (partida_id, articulo_id) "
            "SELECT ?, id FROM articulos",
            (partida_id,),
        )
        cursor.executemany(
            "INSERT OR IGNORE INTO controles_partida "
            "(partida_id, accion, tecla) VALUES (?, ?, ?)",
            (
                (partida_id, accion, tecla)
                for accion, tecla in CONTROLES_PREDETERMINADOS.items()
            ),
        )

    def cargar_economia(self):
        cursor = self.conexion.execute(
            "SELECT dinero FROM economia_partida WHERE partida_id = ?",
            (self.partida_id,),
        )
        fila = cursor.fetchone()
        if fila is None:
            raise RuntimeError("No existe el saldo de la partida activa.")
        inventario = {
            codigo: 0
            for codigo in ("harina", "huevo", "manzana", "leche", "pay_manzana")
        }
        cursor = self.conexion.execute(
            "SELECT a.codigo, ip.cantidad FROM inventario_partida ip "
            "JOIN articulos a ON a.id = ip.articulo_id "
            "WHERE ip.partida_id = ?",
            (self.partida_id,),
        )
        inventario.update(dict(cursor.fetchall()))
        return {"dinero": fila[0], "inventario": inventario}

    def cargar_controles(self):
        cursor = self.conexion.execute(
            "SELECT accion, tecla FROM controles_partida WHERE partida_id = ?",
            (self.partida_id,),
        )
        controles = CONTROLES_PREDETERMINADOS.copy()
        controles.update(dict(cursor.fetchall()))
        return controles

    def guardar_control(self, accion, tecla):
        if accion not in CONTROLES_PREDETERMINADOS:
            raise ValueError("La acción seleccionada no tiene una tecla configurable.")
        if not isinstance(tecla, int) or tecla < 0:
            raise ValueError("La tecla seleccionada no es válida.")
        if tecla in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_TAB):
            raise ValueError("Esc, Enter y Tab están reservadas para los menús.")
        try:
            self.conexion.execute(
                "INSERT INTO controles_partida (partida_id, accion, tecla) "
                "VALUES (?, ?, ?) ON CONFLICT(partida_id, accion) "
                "DO UPDATE SET tecla = excluded.tecla",
                (self.partida_id, accion, tecla),
            )
            self.conexion.commit()
        except sqlite3.IntegrityError as error:
            self.conexion.rollback()
            raise ValueError("Esa tecla ya está asignada a otra acción.") from error
        except sqlite3.Error:
            self.conexion.rollback()
            raise
        return self.cargar_controles()

    def restablecer_controles(self):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "DELETE FROM controles_partida WHERE partida_id = ?",
                (self.partida_id,),
            )
            cursor.executemany(
                "INSERT INTO controles_partida (partida_id, accion, tecla) "
                "VALUES (?, ?, ?)",
                (
                    (self.partida_id, accion, tecla)
                    for accion, tecla in CONTROLES_PREDETERMINADOS.items()
                ),
            )
            self.conexion.commit()
        except sqlite3.Error:
            self.conexion.rollback()
            raise
        return self.cargar_controles()

    def comprar_articulo(self, codigo):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "SELECT id, precio FROM articulos "
                "WHERE codigo = ? AND vendible = 1",
                (codigo,),
            )
            articulo = cursor.fetchone()
            if articulo is None:
                raise ValueError("El artículo no está disponible en la tienda.")
            articulo_id, precio = articulo
            cursor.execute(
                "UPDATE economia_partida SET dinero = dinero - ? "
                "WHERE partida_id = ? AND dinero >= ?",
                (precio, self.partida_id, precio),
            )
            if cursor.rowcount == 0:
                if cursor.execute(
                    "SELECT 1 FROM economia_partida WHERE partida_id = ?",
                    (self.partida_id,),
                ).fetchone() is None:
                    raise RuntimeError("No existe la economía de la partida activa.")
                raise ValueError("No tienes suficiente dinero.")
            cursor.execute(
                "UPDATE inventario_partida SET cantidad = cantidad + 1 "
                "WHERE partida_id = ? AND articulo_id = ?",
                (self.partida_id, articulo_id),
            )
            if cursor.rowcount == 0:
                raise RuntimeError("El inventario de la partida no está inicializado.")
            cursor.execute(
                "INSERT INTO movimientos_economia "
                "(partida_id, articulo_id, tipo, cantidad, cambio_dinero, detalle) "
                "VALUES (?, ?, 'compra', 1, ?, ?)",
                (
                    self.partida_id,
                    articulo_id,
                    -precio,
                    f"Compra de {codigo}",
                ),
            )
            self.conexion.commit()
            return self.cargar_economia()
        except (ValueError, RuntimeError):
            self.conexion.rollback()
            raise
        except sqlite3.Error:
            self.conexion.rollback()
            raise

    def cocinar_receta(self, codigo):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "SELECT id, producto_id FROM recetas WHERE codigo = ?",
                (codigo,),
            )
            receta = cursor.fetchone()
            if receta is None:
                raise ValueError("La receta seleccionada no existe.")
            receta_id, producto_id = receta
            ingredientes = cursor.execute(
                "SELECT articulo_id, cantidad FROM ingredientes_receta "
                "WHERE receta_id = ?",
                (receta_id,),
            ).fetchall()
            if not ingredientes:
                raise RuntimeError("La receta no tiene ingredientes configurados.")
            for articulo_id, cantidad in ingredientes:
                cursor.execute(
                    "SELECT cantidad FROM inventario_partida "
                    "WHERE partida_id = ? AND articulo_id = ?",
                    (self.partida_id, articulo_id),
                )
                fila = cursor.fetchone()
                if fila is None or fila[0] < cantidad:
                    self.conexion.rollback()
                    return False, self.cargar_economia()
            for articulo_id, cantidad in ingredientes:
                cursor.execute(
                    "UPDATE inventario_partida SET cantidad = cantidad - ? "
                    "WHERE partida_id = ? AND articulo_id = ?",
                    (cantidad, self.partida_id, articulo_id),
                )
            cursor.execute(
                "UPDATE inventario_partida SET cantidad = cantidad + 1 "
                "WHERE partida_id = ? AND articulo_id = ?",
                (self.partida_id, producto_id),
            )
            if cursor.rowcount == 0:
                raise RuntimeError("El inventario del producto no está inicializado.")
            cursor.execute(
                "INSERT INTO movimientos_economia "
                "(partida_id, articulo_id, tipo, cantidad, detalle) "
                "VALUES (?, ?, 'elaboracion', 1, ?)",
                (self.partida_id, producto_id, f"Elaboración de {codigo}"),
            )
            self.conexion.commit()
            return True, self.cargar_economia()
        except (ValueError, RuntimeError):
            self.conexion.rollback()
            raise
        except sqlite3.Error:
            self.conexion.rollback()
            raise

    def consumir_articulo(self, codigo):
        try:
            cursor = self.conexion.cursor()
            cursor.execute(
                "SELECT id FROM articulos WHERE codigo = ? AND consumible = 1",
                (codigo,),
            )
            articulo = cursor.fetchone()
            if articulo is None:
                raise ValueError("El artículo no se puede consumir.")
            articulo_id = articulo[0]
            cursor.execute(
                "UPDATE inventario_partida SET cantidad = cantidad - 1 "
                "WHERE partida_id = ? AND articulo_id = ? AND cantidad > 0",
                (self.partida_id, articulo_id),
            )
            if cursor.rowcount == 0:
                self.conexion.rollback()
                return False, self.cargar_economia()
            cursor.execute(
                "INSERT INTO movimientos_economia "
                "(partida_id, articulo_id, tipo, cantidad, detalle) "
                "VALUES (?, ?, 'consumo', 1, ?)",
                (self.partida_id, articulo_id, f"Consumo de {codigo}"),
            )
            self.conexion.commit()
            return True, self.cargar_economia()
        except ValueError:
            self.conexion.rollback()
            raise
        except sqlite3.Error:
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
            return 0
        try:
            combate_id = self.combate_id
            cursor = self.conexion.cursor()
            cursor.execute(
                "UPDATE combates SET resultado = ?, salud_jugador = ?, "
                "salud_enemigo = ?, finalizado_en = CURRENT_TIMESTAMP "
                "WHERE id = ? AND resultado = 'en_curso'",
                (
                    resultado,
                    max(0, salud_jugador),
                    max(0, salud_enemigo),
                    combate_id,
                ),
            )
            recompensa = 0
            if cursor.rowcount and resultado == "victoria":
                cursor.execute(
                    "SELECT dinero FROM economia_partida WHERE partida_id = ?",
                    (self.partida_id,),
                )
                saldo_anterior = cursor.fetchone()[0]
                cursor.execute(
                    "UPDATE economia_partida SET dinero = MIN(999999, dinero + ?) "
                    "WHERE partida_id = ?",
                    (self.RECOMPENSA_VICTORIA, self.partida_id),
                )
                cursor.execute(
                    "SELECT dinero FROM economia_partida WHERE partida_id = ?",
                    (self.partida_id,),
                )
                recompensa = cursor.fetchone()[0] - saldo_anterior
                cursor.execute(
                    "INSERT INTO movimientos_economia "
                    "(partida_id, combate_id, tipo, cantidad, cambio_dinero, detalle) "
                    "VALUES (?, ?, 'recompensa', 1, ?, ?)",
                    (
                        self.partida_id,
                        combate_id,
                        recompensa,
                        f"Victoria en combate: +{recompensa} monedas",
                    ),
                )
            self.conexion.commit()
            self.combate_id = None
            return recompensa
        except ValueError:
            self.conexion.rollback()
            raise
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
            "combates": (
                "SELECT c.*, ee.partida_id AS _partida, e.nombre AS _enemigo "
                "FROM combates c "
                "JOIN estado_enemigo ee ON ee.id = c.estado_enemigo_id "
                "JOIN enemigos e ON e.id = ee.enemigo_id "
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
            "tienda": "SELECT * FROM vista_tienda ",
            "inventario": "SELECT * FROM vista_inventario ",
            "economia": "SELECT * FROM vista_economia ",
            "recetas": "SELECT * FROM vista_recetas ",
            "controles": "SELECT * FROM vista_controles ",
        }
        cursor = self.conexion.execute(
            consultas[tabla] + "ORDER BY id LIMIT ? OFFSET ?",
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
            elif tabla == "combates":
                resumen = (
                    f"Combate #{registro['id']} · Partida "
                    f"#{registro['_partida']} · {registro['_enemigo']} · "
                    f"{registro['resultado']} · {registro['dificultad']}"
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
            elif tabla == "enemigos":
                resumen = (
                    f"{registro['nombre']} · Mentalidad: "
                    f"{registro['personalidad']}"
                )
            elif tabla == "tienda":
                precio = (
                    f"{registro['precio']} monedas"
                    if registro["precio"] is not None
                    else "no vendible"
                )
                resumen = f"{registro['nombre']} · {precio}"
            elif tabla == "inventario":
                resumen = (
                    f"Partida #{registro['partida_id']} · "
                    f"{registro['articulo']} x{registro['cantidad']}"
                )
            elif tabla == "economia":
                resumen = (
                    f"{registro['tipo'].capitalize()} · {registro['detalle']} · "
                    f"{registro['cambio_dinero']:+} monedas"
                )
            elif tabla == "recetas":
                resumen = (
                    f"{registro['receta']} → {registro['producto']} · "
                    f"{registro['ingredientes']}"
                )
            else:
                tecla = pygame.key.name(registro["tecla"])
                resumen = (
                    f"Partida #{registro['partida_id']} · "
                    f"{ETIQUETAS_CONTROLES.get(registro['accion'], registro['accion'])} "
                    f"→ {tecla}"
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
        if tabla in self.TABLAS_SOLO_LECTURA:
            raise ValueError("Esta sección es de solo consulta.")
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
        if tabla in self.TABLAS_SOLO_LECTURA:
            raise ValueError("Esta sección es de solo consulta.")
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
        if tabla in self.TABLAS_SOLO_LECTURA:
            raise ValueError("Esta sección es de solo consulta.")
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
