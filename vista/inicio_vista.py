import pygame

from recursos.constantes import ANCHO, ALTO,NEGRO,ROJO


class InicioVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla

        self.fondo = recursos.fondo

        self.titulo = pygame.font.Font(None, 48)

        self.texto = pygame.font.Font(None, 48)
 


    def dibujar(self):


        self.pantalla.blit(self.fondo, (0, 0))

        titulo = self.titulo.render("LUDUS MENTIS", True, NEGRO)

        self.pantalla.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 140))

        texto = self.texto.render("Presiona espacio", True, NEGRO)

        self.pantalla.blit(texto, (ANCHO // 2 - texto.get_width() // 2, 200))

        

