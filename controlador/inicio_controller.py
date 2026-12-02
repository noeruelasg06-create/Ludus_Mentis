import sqlite3

import pygame

from recursos.constantes import CONTROLES_PREDETERMINADOS


class InicioController:
    def __init__(self, partida, vista=None, recursos=None, persistencia=None):
        self.partida = partida
        self.vista = vista
        self.recursos = recursos
        self.persistencia = persistencia

    def reproducir_efecto(self, nombre):
        if self.recursos:
            self.recursos.reproducir_efecto(nombre)

    def actualizar_volumen(self, delta):
        if not self.vista:
            return

        self.vista.volumen = round(
            max(0.0, min(1.0, self.vista.volumen + delta)), 2
        )
        volumen_aplicado = self.vista.volumen if self.vista.sonido_activo else 0.0
        if self.recursos:
            self.recursos.set_volumen(volumen_aplicado)
        elif pygame.mixer.get_init():
            pygame.mixer.music.set_volume(volumen_aplicado)

        if self.vista.sonido_activo and self.vista.volumen > 0:
            self.reproducir_efecto("boton")

    def _guardar_tecla(self, accion, tecla):
        if tecla in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_TAB):
            self.vista.mensaje_controles = "Esc, Enter y Tab están reservadas."
            return
        if self.persistencia:
            try:
                self.partida.controles = self.persistencia.guardar_control(
                    accion,
                    tecla,
                )
            except (ValueError, sqlite3.Error) as error:
                self.vista.mensaje_controles = str(error)
                return
        else:
            if any(
                otra_accion != accion and otra_tecla == tecla
                for otra_accion, otra_tecla in self.partida.controles.items()
            ):
                self.vista.mensaje_controles = (
                    "Esa tecla ya está asignada a otra acción."
                )
                return
            self.partida.controles[accion] = tecla
        self.vista.control_en_espera = None
        self.vista.mensaje_controles = "Tecla guardada."
        self.reproducir_efecto("boton")

    def _restablecer_controles(self):
        try:
            if self.persistencia:
                self.partida.controles = self.persistencia.restablecer_controles()
            else:
                self.partida.controles = CONTROLES_PREDETERMINADOS.copy()
        except sqlite3.Error as error:
            self.vista.mensaje_controles = (
                f"No se pudieron restaurar los controles: {error}"
            )
            return
        self.vista.control_en_espera = None
        self.vista.mensaje_controles = "Controles predeterminados restaurados."

    def procesar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN:
                if self.vista and self.vista.fase == "controles":
                    if self.vista.control_en_espera:
                        self._guardar_tecla(
                            self.vista.control_en_espera,
                            evento.key,
                        )
                    elif evento.key == pygame.K_ESCAPE:
                        self.vista.fase = "ajustes"
                    continue
                if (
                    evento.key == pygame.K_t
                    and self.vista
                    and self.vista.fase == "cargando"
                ):
                    self.vista.saltar_intro()
                elif evento.key == pygame.K_SPACE:
                    self.reproducir_efecto("iniciar")
                    self.partida.estado = "principal"
                elif evento.key == pygame.K_ESCAPE and self.vista and self.vista.fase == "ajustes":
                    self.reproducir_efecto("cancelar")
                    self.vista.fase = "menu"

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if not self.vista or self.vista.fase == "cargando":
                    continue

                pos = evento.pos
                if self.vista.fase == "menu":
                    if self.vista.btn_play.collidepoint(pos):
                        self.reproducir_efecto("iniciar")
                        self.partida.estado = "principal"
                    elif self.vista.btn_ajustes.collidepoint(pos):
                        self.reproducir_efecto("boton")
                        self.vista.fase = "ajustes"
                    elif self.vista.btn_salir.collidepoint(pos):
                        self.reproducir_efecto("cancelar")
                        self.partida.activa = False

                elif self.vista.fase == "ajustes":
                    if self.vista.btn_toggle_sonido.collidepoint(pos):
                        self.vista.sonido_activo = not self.vista.sonido_activo
                        vol = self.vista.volumen if self.vista.sonido_activo else 0.0
                        if self.recursos:
                            self.recursos.set_volumen(vol)
                        elif pygame.mixer.get_init():
                            pygame.mixer.music.set_volume(vol)
                        if self.vista.sonido_activo:
                            self.reproducir_efecto("boton")
                    elif self.vista.btn_volumen_bajar.collidepoint(pos):
                        self.actualizar_volumen(-0.1)
                    elif self.vista.btn_volumen_subir.collidepoint(pos):
                        self.actualizar_volumen(0.1)
                    elif self.vista.btn_volver.collidepoint(pos):
                        self.reproducir_efecto("cancelar")
                        self.vista.fase = "menu"
                    elif self.vista.btn_controles.collidepoint(pos):
                        self.reproducir_efecto("boton")
                        self.vista.control_en_espera = None
                        self.vista.mensaje_controles = ""
                        self.vista.fase = "controles"
                    elif self.vista.btn_consultas.collidepoint(pos):
                        self.reproducir_efecto("iniciar")
                        self.partida.estado = "consultas"
                elif self.vista.fase == "controles":
                    for accion, rect in self.vista.rectangulos_controles.items():
                        if rect.collidepoint(pos):
                            self.vista.control_en_espera = accion
                            self.vista.mensaje_controles = ""
                            break
                    else:
                        if self.vista.btn_restablecer_controles.collidepoint(pos):
                            self._restablecer_controles()
                        elif self.vista.btn_volver_controles.collidepoint(pos):
                            self.vista.control_en_espera = None
                            self.vista.mensaje_controles = ""
                            self.vista.fase = "ajustes"