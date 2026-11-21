import pygame

from recursos.constantes import ANCHO, ALTO,NEGRO,ROJO


class CombateVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla
        self.fondo_combate = recursos.fondo_combate
        self.lado_actual = "derecha"
        self.recursos = recursos
        self.accion_actual = None

        self.frames_actuales = recursos.animaciones["idle_derecha_mascota"]
        self.frame_actual = 0
        self.contador = 0
        self.animacion_actual = "idle_derecha_mascota"

        

    


    def dibujar(self, mascota_x, mascota_y):


        self.pantalla.blit(self.fondo_combate, (0, 0))

        self.pantalla.blit(self.frames_actuales[self.frame_actual], (mascota_x, mascota_y))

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



        