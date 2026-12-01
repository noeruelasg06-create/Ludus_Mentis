import pygame

from pathlib import Path

from recursos.constantes import (
    ANCHO,
    ALTO,
    FONDO,
    FONDO_2,
    FONDO_3,
    FONDO_COMBATE,
    FONDOS_PRINCIPAL,
)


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

        self.fondo_combate = pygame.image.load(
            str(self.ruta / FONDO_COMBATE)
        ).convert_alpha()

        self.fondo_combate = pygame.transform.scale(
            self.fondo_combate, (ANCHO, ALTO)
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
            "idle_derecha_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2),
            "idle_izquierda_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2,True),
            
            "run_derecha_mascota": self.cargar_frames("a/Warrior_Run.png", 6,2),
            "run_izquierda_mascota": self.cargar_frames("a/Warrior_Run.png", 6,2,True),
            "salto_derecha_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2),
            "salto_izquierda_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2,True),
            "ataque_derecha_mascota": self.cargar_frames("a/Warrior_Attack1.png", 4,2),
            "ataque_izquierda_mascota": self.cargar_frames("a/Warrior_Attack1.png",4 ,2,True),
            "bloqueo_derecha_mascota": self.cargar_frames("a/guerrero_defensa.png", 6,2),
            "bloqueo_izquierda_mascota": self.cargar_frames("a/guerrero_defensa.png", 6,2,True),

        }
        self.animaciones["idle_mascota"] = self.animaciones["idle_derecha_mascota"]

    def cargar_frames(self, nombre, cantidad, escala=1, voltear=False):

        hoja = pygame.image.load(
            str(self.ruta / "assets" / nombre)
        ).convert_alpha()

        ancho_frame = hoja.get_width() // cantidad
        alto_frame = hoja.get_height()

        frames = []

        for indice in range(cantidad):
            rect = pygame.Rect(
                indice * ancho_frame, 0, ancho_frame, alto_frame
            )

            frame = hoja.subsurface(rect).copy()

            if escala != 1:
                frame = pygame.transform.scale(
                    frame,
                    (int(ancho_frame * escala), int(alto_frame * escala))
                )

            if voltear:
                frame = pygame.transform.flip(frame, True, False)

            frames.append(frame)

        return frames


 