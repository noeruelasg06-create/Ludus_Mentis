import queue
import threading
import unicodedata

import pygame

from recursos.constantes import (
    DIALOGO_CONFIANZA_INICIAL,
    DIALOGO_ESTADISTICA_MAXIMA,
    DIALOGO_ESTADISTICA_MINIMA,
    DIALOGO_MIEDO_INICIAL,
    DIALOGO_MAX_CARACTERES,
    DIALOGO_TURNOS_MAXIMOS,
    DIALOGO_UMBRAL_PERSUASION,
    DIALOGO_VELOCIDAD_CARGA,
)
from recursos.ia_dialogo import DialogoIA


class DialogoController:
    def __init__(self, partida, recursos=None, persistencia=None):
        self.partida = partida
        self.recursos = recursos
        self.persistencia = persistencia
        if self.persistencia is None:
            raise ValueError("El diálogo requiere el repositorio SQLite.")
        self.personajes = self.persistencia.listar_enemigos()
        if not self.personajes:
            raise RuntimeError("SQLite no contiene enemigos para el diálogo.")
        self.estado_enemigo_db_id = None
        self.conversacion_db_id = None
        self.ia = DialogoIA()
        self.resultados_ia = queue.Queue()
        self.reiniciar()

    def reproducir_efecto(self, nombre):
        if self.recursos:
            self.recursos.reproducir_efecto(nombre)

    def reiniciar(self):
        self.estado_enemigo_db_id = None
        self.conversacion_db_id = None
        self.partida.dialogo_fase = "selector"
        self.partida.dialogo_seleccion = 0
        self.partida.dialogo_personaje_id = ""
        self.partida.dialogo_enemigo = ""
        self.partida.dialogo_personalidad = ""
        self.partida.dialogo_emocion = "Neutral"
        self.partida.dialogo_confianza = DIALOGO_CONFIANZA_INICIAL
        self.partida.dialogo_miedo = DIALOGO_MIEDO_INICIAL
        self.partida.dialogo_turnos = 0
        self.partida.dialogo_max_turnos = DIALOGO_TURNOS_MAXIMOS
        self.partida.dialogo_texto_ia = ""
        self.partida.dialogo_letras = 0
        self.partida.dialogo_scroll = 0
        self.partida.dialogo_scroll_max = 0
        self.partida.dialogo_input = ""
        self.partida.dialogo_pensando = False
        self.partida.dialogo_error = ""
        self.partida.dialogo_afectado = None
        self.partida.dialogo_resultado = ""
        self.partida.dialogo_carga = 0
        self.partida.dialogo_historial = []
        self.partida.dialogo_ultimo_msg = ""
        self.partida.combate_evitar_aereo = False

    def procesar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False
            elif (
                evento.type == pygame.MOUSEWHEEL
                and self.partida.dialogo_fase == "chat"
                and not self.partida.dialogo_pensando
            ):
                self._mover_scroll(-evento.y)
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_t and self._puede_saltar_fase():
                    self.saltar_fase()
                    continue

                if self.partida.dialogo_fase == "selector":
                    personajes = tuple(
                        personaje["codigo"] for personaje in self.personajes
                    )
                    if evento.key in (pygame.K_UP, pygame.K_DOWN):
                        self.reproducir_efecto("boton")
                        paso = -1 if evento.key == pygame.K_UP else 1
                        self.partida.dialogo_seleccion = (
                            self.partida.dialogo_seleccion + paso
                        ) % len(personajes)
                    elif evento.key == pygame.K_RETURN:
                        self.reproducir_efecto("boton")
                        personaje_id = personajes[
                            self.partida.dialogo_seleccion
                        ]
                        self.preparar_instrucciones(personaje_id)
                elif self.partida.dialogo_fase == "instrucciones":
                    if evento.key == pygame.K_RETURN:
                        self.reproducir_efecto("iniciar")
                        self.iniciar_chat()
                elif (
                    self.partida.dialogo_fase == "chat"
                    and not self.partida.dialogo_pensando
                ):
                    if evento.key == pygame.K_UP:
                        self._mover_scroll(-1)
                    elif evento.key == pygame.K_DOWN:
                        self._mover_scroll(1)
                    elif evento.key == pygame.K_RETURN:
                        mensaje = self.partida.dialogo_input.strip()
                        if mensaje:
                            self.reproducir_efecto("boton")
                            self.iniciar_consulta_ia(mensaje)
                    elif evento.key == pygame.K_BACKSPACE:
                        self.partida.dialogo_input = self.partida.dialogo_input[:-1]
                    elif evento.key == pygame.K_TAB:
                        self.reproducir_efecto("iniciar")
                        self.preparar_transicion("combate")
                    elif (
                        len(self.partida.dialogo_input) < DIALOGO_MAX_CARACTERES
                        and evento.unicode.isprintable()
                    ):
                        self.partida.dialogo_input += evento.unicode
                elif self.partida.dialogo_fase == "conclusion":
                    if evento.key == pygame.K_RETURN:
                        self.reproducir_efecto("iniciar")
                        self.partida.dialogo_fase = "cargando"

    def _puede_saltar_fase(self):
        if self.partida.dialogo_fase != "chat":
            return True
        return self.partida.dialogo_pensando or not self.partida.dialogo_input

    def saltar_fase(self):
        fase = self.partida.dialogo_fase
        if fase == "selector":
            personaje_id = self.personajes[
                self.partida.dialogo_seleccion
            ]["codigo"]
            self.preparar_instrucciones(personaje_id)
        elif fase == "instrucciones":
            self.iniciar_chat()
        elif fase == "chat":
            self.partida.dialogo_pensando = False
            self.partida.dialogo_input = ""
            self.preparar_transicion("combate")
        elif fase == "conclusion":
            self.partida.dialogo_fase = "cargando"
            self.partida.dialogo_carga = 0
        elif fase == "cargando":
            self._finalizar_transicion()

    def _mover_scroll(self, delta):
        scroll_actual = getattr(self.partida, "dialogo_scroll", 0)
        scroll_max = getattr(self.partida, "dialogo_scroll_max", 0)
        self.partida.dialogo_scroll = max(0, min(scroll_max, scroll_actual + delta))

    def actualizar(self):
        if self.partida.dialogo_pensando:
            try:
                resultado = self.resultados_ia.get_nowait()
            except queue.Empty:
                pass
            else:
                self.partida.dialogo_pensando = False
                self.procesar_resultado_ia(resultado)

        if self.partida.dialogo_fase == "cargando":
            self.partida.dialogo_carga += DIALOGO_VELOCIDAD_CARGA
            if self.partida.dialogo_carga >= DIALOGO_ESTADISTICA_MAXIMA:
                self._finalizar_transicion()

    def _finalizar_transicion(self):
        es_victoria = self.partida.dialogo_resultado == "victoria"
        self.partida.dialogo_fase = "selector"
        self.partida.dialogo_carga = 0
        self.partida.estado = "principal" if es_victoria else "combate"
        self.reproducir_efecto("victoria" if es_victoria else "derrota")

    def preparar_instrucciones(self, personaje_id):
        personaje = self.persistencia.obtener_enemigo(personaje_id)
        self.partida.dialogo_personaje_id = personaje_id
        self.partida.dialogo_enemigo = personaje["nombre"]
        self.partida.dialogo_personalidad = personaje["personalidad"]
        self.partida.dialogo_saludo_inicial = personaje["saludo"]
        if self.persistencia:
            estado = self.persistencia.obtener_estado_enemigo(
                personaje_id,
                DIALOGO_CONFIANZA_INICIAL,
                DIALOGO_MIEDO_INICIAL,
            )
            self.estado_enemigo_db_id = estado["id"]
            self.partida.dialogo_confianza = estado["confianza"]
            self.partida.dialogo_miedo = estado["miedo"]
            self.partida.dialogo_emocion = estado["emocion"]
        self.partida.dialogo_fase = "instrucciones"

    def iniciar_chat(self):
        if not self.persistencia:
            self.partida.dialogo_emocion = "Cauteloso"
            self.partida.dialogo_confianza = DIALOGO_CONFIANZA_INICIAL
            self.partida.dialogo_miedo = DIALOGO_MIEDO_INICIAL
        self.partida.dialogo_turnos = 0
        self.partida.dialogo_fase = "chat"
        self.partida.dialogo_historial = []
        self.partida.dialogo_texto_ia = self.partida.dialogo_saludo_inicial
        self.partida.dialogo_letras = 0
        self.partida.dialogo_scroll = 0
        self.partida.dialogo_scroll_max = 0
        self.partida.dialogo_input = ""
        self.partida.dialogo_error = ""
        self.partida.dialogo_afectado = None
        if self.persistencia and self.estado_enemigo_db_id is not None:
            self.conversacion_db_id = self.persistencia.iniciar_conversacion(
                self.estado_enemigo_db_id
            )

    def iniciar_consulta_ia(self, mensaje):
        self.partida.dialogo_ultimo_msg = mensaje
        self.partida.dialogo_input = ""
        self.partida.dialogo_pensando = True
        self.partida.dialogo_error = ""

        estado = {
            "emocion": self.partida.dialogo_emocion,
            "confianza": self.partida.dialogo_confianza,
            "miedo": self.partida.dialogo_miedo,
        }
        historial = list(self.partida.dialogo_historial)
        personaje_id = self.partida.dialogo_personaje_id
        personaje = self.persistencia.obtener_enemigo(personaje_id)

        threading.Thread(
            target=self._consultar_ia,
            args=(personaje, estado, historial, mensaje),
            daemon=True,
        ).start()

    def _consultar_ia(self, personaje, estado, historial, mensaje):
        try:
            resultado = self.ia.responder(
                personaje, estado, historial, mensaje
            )
        except Exception as error:
            self.resultados_ia.put({"error": str(error)})
        else:
            self.resultados_ia.put({"resultado": resultado})

    def procesar_resultado_ia(self, paquete):
        if "error" in paquete:
            self.partida.dialogo_error = paquete["error"]
            self.partida.dialogo_input = self.partida.dialogo_ultimo_msg
            return

        resultado = paquete["resultado"]
        self.partida.dialogo_historial.append(
            {
                "mensaje": self.partida.dialogo_ultimo_msg,
                "resultado": resultado,
            }
        )
        self.partida.dialogo_turnos += 1
        self.partida.dialogo_afectado = resultado["afecta"]

        if resultado["afecta"]:
            self.partida.dialogo_emocion = resultado["emocion"]
            self.partida.dialogo_confianza = self._limitar_estadistica(
                self.partida.dialogo_confianza + resultado["delta_confianza"]
            )
            self.partida.dialogo_miedo = self._limitar_estadistica(
                self.partida.dialogo_miedo + resultado["delta_miedo"]
            )

        if self._insulta_ataques_aereos(self.partida.dialogo_ultimo_msg):
            confianza_victoria = 100 - self.partida.dialogo_miedo
            if confianza_victoria >= 60:
                self.partida.combate_evitar_aereo = True

        if self.persistencia and self.conversacion_db_id is not None:
            self.persistencia.guardar_turno(
                self.conversacion_db_id,
                self.partida.dialogo_ultimo_msg,
                resultado["respuesta"],
                self.partida.dialogo_emocion,
                resultado["delta_confianza"],
                resultado["delta_miedo"],
                self.partida.dialogo_confianza,
                self.partida.dialogo_miedo,
            )

        self.partida.dialogo_texto_ia = (
            f"[{self.partida.dialogo_enemigo}]: {resultado['respuesta']}"
        )
        self.partida.dialogo_letras = 0
        self.partida.dialogo_scroll = 0
        self.partida.dialogo_scroll_max = 0
        self.partida.dialogo_error = ""

        suma_emocional = (
            self.partida.dialogo_confianza + self.partida.dialogo_miedo
        )
        if suma_emocional >= DIALOGO_UMBRAL_PERSUASION:
            self.preparar_transicion("victoria")
        elif self.partida.dialogo_turnos >= DIALOGO_TURNOS_MAXIMOS:
            self.preparar_transicion("combate")

    @staticmethod
    def _limitar_estadistica(valor):
        return max(
            DIALOGO_ESTADISTICA_MINIMA,
            min(DIALOGO_ESTADISTICA_MAXIMA, valor),
        )

    @staticmethod
    def _insulta_ataques_aereos(mensaje):
        texto = unicodedata.normalize("NFD", mensaje.casefold())
        texto = "".join(
            caracter for caracter in texto
            if unicodedata.category(caracter) != "Mn"
        )
        insulto = any(
            palabra in texto
            for palabra in ("cobarde", "cobardia", "miedoso", "cagon")
        )
        ataque_aereo = any(
            frase in texto
            for frase in (
                "ataque aereo",
                "ataques aereos",
                "ataque desde el aire",
                "ataques desde el aire",
                "atacar desde el aire",
                "ataques a distancia",
            )
        )
        elogio = any(
            frase in texto
            for frase in ("no eres cobarde", "no eres un cobarde", "no te considero cobarde")
        )
        return insulto and ataque_aereo and not elogio

    def preparar_transicion(self, resultado):
        self.partida.dialogo_resultado = resultado
        if self.persistencia and self.conversacion_db_id is not None:
            self.persistencia.finalizar_conversacion(
                self.conversacion_db_id,
                resultado,
            )
            self.conversacion_db_id = None
        if resultado == "victoria":
            self.partida.dialogo_texto_ia = (
                "Negociación exitosa: el adversario acepta no combatir."
            )
        else:
            self.partida.dialogo_texto_ia = (
                "Negociación terminada: comenzará el combate."
            )
        self.partida.dialogo_fase = "conclusion"
        self.partida.dialogo_carga = 0