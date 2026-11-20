import pygame


class JuegoView:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla

        self.fondo = recursos.fondo
 


    def dibujar(self):

        self.pantalla.blit(self.fondo, (0, 0))