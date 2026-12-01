import pygame
from recursos.constantes import ANCHO, ALTO, NEGRO


class PrincipalVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla
        self.partida = partida
        self.recursos = recursos

        self.frames = recursos.animaciones["idle_mascota"]
        self.frame = 0
        self.contador = 0

        self.fuente_boton = pygame.font.Font(None, 26)

        margen_x = max(12, int(ANCHO * 0.025))
        margen_y = max(12, int(ALTO * 0.025))
        ancho_btn_superior = int(ANCHO * 0.12)
        alto_btn_superior = max(34, int(ALTO * 0.057))
        separacion_superior = max(8, int(ANCHO * 0.01))
        self.btn_salir = pygame.Rect(
            ANCHO - ancho_btn_superior - margen_x,
            margen_y,
            ancho_btn_superior,
            alto_btn_superior,
        )
        self.btn_menu = pygame.Rect(
            self.btn_salir.x - ancho_btn_superior - separacion_superior,
            margen_y,
            ancho_btn_superior,
            alto_btn_superior,
        )

        self.btn_habitaciones = self._crear_botones_habitacion(margen_x, margen_y)
        self._botones_accion = self._crear_botones_accion(margen_x)

    def _crear_botones_habitacion(self, margen_x, margen_y):
        nombres = (
            ("sala", "Sala"),
            ("habitacion", "Habitación"),
            ("cocina", "Cocina"),
            ("bano", "Baño"),
        )
        alto = max(42, int(ALTO * 0.075))
        separacion = max(6, int(ANCHO * 0.012))
        y = ALTO - margen_y - alto
        ancho = (ANCHO - 2 * margen_x - 3 * separacion) // 4
        return {
            habitacion: pygame.Rect(
                margen_x + indice * (ancho + separacion),
                y,
                ancho,
                alto,
            )
            for indice, (habitacion, _) in enumerate(nombres)
        }

    def _crear_botones_accion(self, margen_x):
        acciones = {
            "habitacion": ("Descansar",),
            "sala": ("Comprar", "Combatir"),
            "cocina": ("Comer", "Cocinar"),
            "bano": ("Duchar",),
        }
        botones = {}
        ancho = int(ANCHO * 0.2)
        alto = max(40, int(ALTO * 0.07))
        separacion = max(8, int(ALTO * 0.018))
        y_inicial = int(ALTO * 0.34)

        for habitacion, nombres in acciones.items():
            botones[habitacion] = {
                nombre: pygame.Rect(
                    margen_x,
                    y_inicial + indice * (alto + separacion),
                    ancho,
                    alto,
                )
                for indice, nombre in enumerate(nombres)
            }
        return botones

    @property
    def btn_acciones(self):
        return self._botones_accion[self.partida.habitacion]

    def _dibujar_boton(self, rect, texto, hover=False, activo=False):
        if activo:
            color_fondo = (70, 105, 155)
        elif hover:
            color_fondo = (65, 65, 75)
        else:
            color_fondo = (35, 35, 40)
        pygame.draw.rect(self.pantalla, color_fondo, rect, border_radius=6)
        pygame.draw.rect(self.pantalla, NEGRO, rect, 2, border_radius=6)

        surf_txt = self.fuente_boton.render(texto, True, (255, 255, 255))
        rect_txt = surf_txt.get_rect(center=rect.center)
        self.pantalla.blit(surf_txt, rect_txt)

    def dibujar(self):

        fondo = self.recursos.fondos_principal[self.partida.habitacion]
        self.pantalla.blit(fondo, (0, 0))
        self.pantalla.blit(self.frames[self.frame], (300, 250))

        pos_mouse = pygame.mouse.get_pos()
        self._dibujar_boton(self.btn_menu, "MENÚ", self.btn_menu.collidepoint(pos_mouse))
        self._dibujar_boton(self.btn_salir, "SALIR", self.btn_salir.collidepoint(pos_mouse))
        nombres_habitacion = {
            "sala": "Sala",
            "habitacion": "Habitación",
            "cocina": "Cocina",
            "bano": "Baño",
        }
        for habitacion, boton in self.btn_habitaciones.items():
            self._dibujar_boton(
                boton,
                nombres_habitacion[habitacion],
                boton.collidepoint(pos_mouse),
                habitacion == self.partida.habitacion,
            )

        for nombre, boton in self.btn_acciones.items():
            self._dibujar_boton(boton, nombre, boton.collidepoint(pos_mouse))

    def actualizar(self):

        self.contador += 1

        if self.contador >= 15:

            self.contador = 0

            self.frame += 1

            if self.frame >= len(self.frames):

                self.frame = 0
