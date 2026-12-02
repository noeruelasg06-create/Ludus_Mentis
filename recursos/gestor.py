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

        self.items = {
            "suciedad": self.cargar_item(("item_suciedad.png",), (28, 28)),
            "burbujas": self.cargar_item(
                ("item_burbujas.png", "burbujas.png"), (28, 28)
            ),
            "jabon": self.cargar_item(("item_jabon.png",), (76, 76)),
            "ducha_0": self.cargar_item(("item_ducha_0.png",), (76, 76)),
            "ducha_1": self.cargar_item(("item_ducha_1.png",), (76, 76)),
            "harina": self.cargar_item(("item_harina.png",), (72, 72)),
            "huevo": self.cargar_item(("item_huevo.png",), (72, 72)),
            "manzana": self.cargar_item(("item_manzana.png",), (72, 72)),
            "leche": self.cargar_item(("item_leche.png",), (72, 72)),
            "pay_manzana": self.cargar_item(
                ("item_pie_manzana.png",), (84, 84)
            ),
        }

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

    def cargar_item(self, nombres, tamaño):
        for nombre in nombres:
            ruta = self.ruta / "assets" / "items" / nombre
            if not ruta.is_file():
                continue

            imagen = pygame.image.load(str(ruta)).convert_alpha()
            limites = imagen.get_bounding_rect()
            if limites.width == 0 or limites.height == 0:
                return None

            imagen = imagen.subsurface(limites).copy()
            escala = min(
                tamaño[0] / imagen.get_width(),
                tamaño[1] / imagen.get_height(),
            )
            dimensiones = (
                max(1, int(imagen.get_width() * escala)),
                max(1, int(imagen.get_height() * escala)),
            )
            imagen = pygame.transform.smoothscale(imagen, dimensiones)

            lienzo = pygame.Surface(tamaño, pygame.SRCALPHA)
            lienzo.blit(
                imagen,
                (
                    (tamaño[0] - dimensiones[0]) // 2,
                    (tamaño[1] - dimensiones[1]) // 2,
                ),
            )
            return lienzo

        return None
