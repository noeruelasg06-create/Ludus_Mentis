import pygame

from recursos.constantes import ANCHO, ALTO,NEGRO,ROJO


class CombateVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla

    


    def dibujar(self):


        self.pantalla.fill(ROJO)


        