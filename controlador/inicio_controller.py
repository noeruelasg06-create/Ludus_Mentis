import pygame


class InicioController:
    def __init__(self, partida, vista=None, recursos=None):
        self.partida = partida
        self.vista = vista
        self.recursos = recursos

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

    def procesar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN:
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
                    elif self.vista.btn_consultas.collidepoint(pos):
                        self.reproducir_efecto("iniciar")
                        self.partida.estado = "consultas"