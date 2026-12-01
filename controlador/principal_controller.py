import pygame


class PrincipalController:

    def __init__(self, partida, vista=None):

        self.partida = partida
        self.vista = vista

    def procesar_eventos(self, eventos):

        for evento in eventos:

            if evento.type == pygame.QUIT:
                self.partida.activa = False

            # este codigo se usa para saber si espacio fue presionado es posible reutilizar para otras opciones
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    print("se pulso espacio, cambio de estado a dialogo")
                    self.partida.estado = "dialogo"
                elif evento.key == pygame.K_ESCAPE:
                    self.partida.estado = "inicio"

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if self.vista:
                    pos = evento.pos
                    if self.vista.btn_menu.collidepoint(pos):
                        self.partida.estado = "inicio"
                    elif self.vista.btn_salir.collidepoint(pos):
                        self.partida.activa = False