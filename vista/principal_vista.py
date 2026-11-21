import pygame

from recursos.constantes import ANCHO, ALTO,NEGRO,ROJO

#ejemplo facil de como hacer una animacion 

class PrincipalVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla

        self.fondo = recursos.fondo_2

        self.frames = recursos.animaciones["idle_mascota"]

        self.frame = 0
        self.contador = 0
 


    def dibujar(self):


        self.pantalla.blit(self.fondo, (0, 0))

        self.pantalla.blit(self.frames[self.frame],(300, 250))


    def actualizar(self):

        self.contador += 1

        if self.contador >= 15:

            self.contador = 0

            self.frame += 1

            if self.frame >= len(self.frames):

                self.frame = 0


