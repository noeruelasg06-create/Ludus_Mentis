import pygame
from recursos.constantes import (
    COMBATE_FRENO_AIRE,
    COMBATE_VELOCIDAD_AIRE,
    GRAVEDAD,
    SALTO_ALTURA,
)

class CombateController:

    def __init__(self, partida):

        self.partida = partida

        self.mascota_pocision_X = 300
        self.mascota_pocision_Y = 240
        self.mascota_suelo_Y = self.mascota_pocision_Y
        self.mascota_movimiento = False
        self.mascota_direccion = "derecha"
        self.mascota_accion = None
        self.teclas_direccion = []
        self.mascota_bloqueando = False
        self.mascota_saltando = False
        self.mascota_velocidad_x = 0
        self.mascota_velocidad_y = 0
   


    def procesar_eventos(self, eventos):

        for evento in eventos:

            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN: 
                if evento.key in (pygame.K_a, pygame.K_d):
                    if evento.key not in self.teclas_direccion:
                        self.teclas_direccion.append(evento.key)

                if evento.key == pygame.K_ESCAPE:
                    self.partida.estado = "inicio"

                if evento.key == pygame.K_j:
                    self.mascota_accion = "ataque"

                if evento.key == pygame.K_k:
                    self.mascota_bloqueando = True

                if evento.key in (pygame.K_w, pygame.K_SPACE):
                    if not self.mascota_saltando:
                        self.mascota_accion = "salto"
                        self.mascota_saltando = True
                        self.mascota_velocidad_x = max(
                            -COMBATE_VELOCIDAD_AIRE,
                            min(self.mascota_velocidad_x, COMBATE_VELOCIDAD_AIRE),
                        )
                        self.mascota_velocidad_y = -SALTO_ALTURA
                
            elif evento.type == pygame.KEYUP:
                if evento.key in self.teclas_direccion:
                    self.teclas_direccion.remove(evento.key)
                elif evento.key == pygame.K_k:
                    self.mascota_bloqueando = False


    def actualizar_movimiento(self, ataque_en_curso=False):

        self.mascota_movimiento = False
        inmovilizado = self.mascota_bloqueando or self.mascota_accion == "ataque" or ataque_en_curso

        if self.mascota_saltando:
            if inmovilizado:
                self.mascota_velocidad_x = 0
            elif self.teclas_direccion:
                tecla_direccion = self.teclas_direccion[-1]
                self.mascota_velocidad_x = (
                    -COMBATE_VELOCIDAD_AIRE
                    if tecla_direccion == pygame.K_a
                    else COMBATE_VELOCIDAD_AIRE
                )
                self.mascota_direccion = (
                    "run_izquierda_mascota"
                    if tecla_direccion == pygame.K_a
                    else "run_derecha_mascota"
                )
                self.mascota_movimiento = True
            else:
                self.mascota_velocidad_x *= COMBATE_FRENO_AIRE

            self.mascota_pocision_X += self.mascota_velocidad_x
            self.mascota_pocision_Y += self.mascota_velocidad_y
            self.mascota_velocidad_y += GRAVEDAD

            if self.mascota_pocision_Y >= self.mascota_suelo_Y:
                self.mascota_pocision_Y = self.mascota_suelo_Y
                self.mascota_saltando = False
                self.mascota_velocidad_x = 0
                self.mascota_velocidad_y = 0

            return

        if inmovilizado:
            self.mascota_velocidad_x = 0
            return

        if not self.teclas_direccion:
            self.mascota_velocidad_x = 0
            return

        tecla_direccion = self.teclas_direccion[-1]

        if tecla_direccion == pygame.K_a:
            self.mascota_velocidad_x = -5
            self.mascota_pocision_X += self.mascota_velocidad_x
            self.mascota_direccion = "run_izquierda_mascota"
            self.mascota_movimiento = True

        elif tecla_direccion == pygame.K_d:
            self.mascota_velocidad_x = 5
            self.mascota_pocision_X += self.mascota_velocidad_x
            self.mascota_direccion = "run_derecha_mascota"
            self.mascota_movimiento = True

            

            
