import pygame

from recursos.constantes import ALTO, ANCHO, COMBATE_CONTROLES_HUD


class CombateVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla
        self.fondo_combate = recursos.fondo_combate
        self.lado_actual = "derecha"
        self.recursos = recursos
        self.accion_actual = None
        self.fuente_controles = pygame.font.Font(None, 20)

        self.frames_actuales = recursos.animaciones["idle_derecha_mascota"]
        self.frame_actual = 0
        self.contador = 0
        self.animacion_actual = "idle_derecha_mascota"

        

    


    def dibujar(self, mascota_x, mascota_y):

        self.pantalla.blit(self.fondo_combate, (0, 0))
        self.pantalla.blit(self.frames_actuales[self.frame_actual], (mascota_x, mascota_y))
        self._dibujar_controles()

    def _dibujar_controles(self):
        alto_panel = 44
        margen = 10
        panel = pygame.Surface((ANCHO - margen * 2, alto_panel), pygame.SRCALPHA)
        pygame.draw.rect(
            panel,
            (10, 16, 28, 220),
            panel.get_rect(),
            border_radius=8,
        )
        self.pantalla.blit(panel, (margen, ALTO - alto_panel - margen))

        ancho_grupo = panel.get_width() / len(COMBATE_CONTROLES_HUD)
        for indice, instruccion in enumerate(COMBATE_CONTROLES_HUD):
            texto = self.fuente_controles.render(instruccion, True, (245, 245, 245))
            rect = texto.get_rect(
                center=(
                    margen + ancho_grupo * (indice + 0.5),
                    ALTO - alto_panel / 2 - margen,
                )
            )
            self.pantalla.blit(texto, rect)

    def actualizar(self, direccion, movimiento, accion=None, bloqueando=False):

        if movimiento:

            self.lado_actual = ("izquierda" if "izquierda" in direccion else "derecha" )

        #inicia una accion solo una vez
        if accion is not None and self.accion_actual is None:

            self.accion_actual = accion
            self.animacion_actual = f"{accion}_{self.lado_actual}_mascota"
            self.frames_actuales = self.recursos.animaciones[self.animacion_actual]
            self.frame_actual = 0
            self.contador = 0

        if self.accion_actual is not None:
            self.contador += 1

            if self.contador >= 5:
                self.contador = 0

                if self.frame_actual < len(self.frames_actuales) - 1:
                    self.frame_actual += 1

                else:
                    self.accion_actual = None

            return 

        if bloqueando:
            animacion = f"bloqueo_{self.lado_actual}_mascota"
        elif movimiento:
            animacion = direccion
        else:
            animacion = f"idle_{self.lado_actual}_mascota"

        if animacion != self.animacion_actual:
            self.animacion_actual = animacion
            self.frames_actuales = self.recursos.animaciones[animacion]
            self.frame_actual = 0
            self.contador = 0 

        self.contador += 1


        if self.contador >= 5:
            self.contador = 0

            self.frame_actual = (self.frame_actual + 1) % len (self.frames_actuales)



        