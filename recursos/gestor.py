import pygame

from pathlib import Path

from recursos.constantes import ANCHO, ALTO, FONDO, FONDO_2, FONDO_3, FONDOS_PRINCIPAL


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

        self.fondo_2 = pygame.image.load(
            str(self.ruta / FONDO_2)
        ).convert()

        self.fondo_2 = pygame.transform.scale(
            self.fondo_2, (ANCHO, ALTO)
        )

        self.fondo_3 = pygame.image.load(
            str(self.ruta / FONDO_3)
        ).convert()

        self.fondo_3 = pygame.transform.scale(
            self.fondo_3, (ANCHO, ALTO)
        )

        self.fondos_principal = {
            habitacion: pygame.transform.scale(
                pygame.image.load(str(self.ruta / ruta)).convert(),
                (ANCHO, ALTO),
            )
            for habitacion, ruta in FONDOS_PRINCIPAL.items()
        }

        #aqui se pueden cargar otros recursos como imágenes, sonidos, etc. 





        # Animaciones
        self.animaciones = {
            "idle": self.cargar_frames("mascota_idle.png", 5,2)
        }


    def cargar_frames(self, nombre, cantidad, escala=1):

        hoja = pygame.image.load(
            str(self.ruta / "assets" / nombre)
        ).convert_alpha()

        ancho = hoja.get_width() // cantidad
        alto = hoja.get_height()

        frames = []

        for i in range(cantidad):

            rect = pygame.Rect(i * ancho, 0, ancho, alto)

            frame = hoja.subsurface(rect).copy()

            if escala != 1:

                frame = pygame.transform.scale(
                    frame,
                    (int(ancho * escala), int(alto * escala))
                )

            frames.append(frame)

        return frames