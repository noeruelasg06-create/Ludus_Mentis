import pygame


class InicioController:
    def __init__(self, partida, vista=None):
        self.partida = partida
        self.vista = vista

    def procesar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    print("se pulso espacio, cambio de estado a principal")
                    self.partida.estado = "principal"
                elif evento.key == pygame.K_ESCAPE and self.vista and self.vista.fase == "ajustes":
                    self.vista.fase = "menu"

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if not self.vista or self.vista.fase == "cargando":
                    continue

                pos = evento.pos
                if self.vista.fase == "menu":
                    if self.vista.btn_play.collidepoint(pos):
                        self.partida.estado = "principal"
                    elif self.vista.btn_ajustes.collidepoint(pos):
                        self.vista.fase = "ajustes"
                    elif self.vista.btn_salir.collidepoint(pos):
                        self.partida.activa = False

                elif self.vista.fase == "ajustes":
                    if self.vista.btn_toggle_sonido.collidepoint(pos):
                        self.vista.sonido_activo = not self.vista.sonido_activo
                        vol = self.vista.volumen if self.vista.sonido_activo else 0.0
                        if pygame.mixer.get_init():
                            pygame.mixer.music.set_volume(vol)
                    elif self.vista.btn_volver.collidepoint(pos):
                        self.vista.fase = "menu"