import pygame


class JuegoController:

    def __init__(self, partida):

        self.partida = partida
        self.activo = True



    def procesar_eventos(self, eventos):

        for evento in eventos:

            if evento.type == pygame.QUIT:

                self.activo = False
                self.partida.activa = False



    def actualizar(self):

        pass
