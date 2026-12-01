import pygame
from recursos.constantes import ANCHO, ALTO, NEGRO, ROJO


# ejemplo facil de como hacer una animacion
class PrincipalVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla
        self.partida = partida
        self.fondo = recursos.fondo_2

        self.frames = recursos.animaciones["idle_mascota"]
        self.frame = 0
        self.contador = 0

        self.fuente_boton = pygame.font.Font(None, 26)

        # Botones arriba a la derecha para no tapar el escenario ni al personaje
        ancho_btn, alto_btn = 95, 34
        margen = 12
        self.btn_salir = pygame.Rect(ANCHO - ancho_btn - margen, margen, ancho_btn, alto_btn)
        self.btn_menu = pygame.Rect(ANCHO - (ancho_btn * 2) - (margen * 2), margen, ancho_btn, alto_btn)

    def _dibujar_boton(self, rect, texto, hover=False):
        color_fondo = ROJO if hover else (35, 35, 40)
        pygame.draw.rect(self.pantalla, color_fondo, rect, border_radius=6)
        pygame.draw.rect(self.pantalla, NEGRO, rect, 2, border_radius=6)

        surf_txt = self.fuente_boton.render(texto, True, (255, 255, 255))
        rect_txt = surf_txt.get_rect(center=rect.center)
        self.pantalla.blit(surf_txt, rect_txt)

    def dibujar(self):

        self.pantalla.blit(self.fondo, (0, 0))
        self.pantalla.blit(self.frames[self.frame], (300, 250))

        pos_mouse = pygame.mouse.get_pos()
        self._dibujar_boton(self.btn_menu, "MENÚ", self.btn_menu.collidepoint(pos_mouse))
        self._dibujar_boton(self.btn_salir, "SALIR", self.btn_salir.collidepoint(pos_mouse))

    def actualizar(self):

        self.contador += 1

        if self.contador >= 15:

            self.contador = 0

            self.frame += 1

            if self.frame >= len(self.frames):

                self.frame = 0
