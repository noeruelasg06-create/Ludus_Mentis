import pygame

from pathlib import Path

from recursos.constantes import ANCHO,ALTO,FPS, FONDO


class GestorRecursos:

    def __init__(self):

        self.ruta = Path(__file__).resolve().parent.parent

        # Cargar fondo
        self.fondo = pygame.image.load(
            str(self.ruta / FONDO)
        ).convert()

        self.fondo = pygame.transform.scale(
            self.fondo, (ANCHO, ALTO)
        )

        # Animaciones
        self.animaciones = {}


    def cargar_frames(self, nombre, cantidad):

        hoja = pygame.image.load(
            str(self.ruta / "assets" / nombre)
        ).convert_alpha()

        ancho = hoja.get_width() // cantidad
        alto = hoja.get_height()

        frames = []

        for i in range(cantidad):

            rect = pygame.Rect(i * ancho, 0, ancho, alto)

            frames.append(hoja.subsurface(rect).copy())

        return frames