import pygame

from recursos.constantes import ANCHO, ALTO,NEGRO,ROJO,AZUL


class DialogoVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla

        self.fondo = recursos.fondo_3

        self.titulo = pygame.font.Font(None, 48)

        self.texto = pygame.font.Font(None, 48)
 


    def dibujar(self):


        self.pantalla.blit(self.fondo, (0, 0))


        