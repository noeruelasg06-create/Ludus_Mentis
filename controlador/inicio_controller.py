import pygame


class InicioController:

    def __init__(self, partida):

        self.partida = partida
   


    def procesar_eventos(self, eventos):

        for evento in eventos:

            if evento.type == pygame.QUIT:
                self.partida.activa = False

            #este codigo se usa para saber si espacio fue presionado es posible reutilizar para otras opciones
            elif evento.type == pygame.KEYDOWN: 
                if evento.key == pygame.K_SPACE:
                    print("se pulso espacio, cambio de estado a principal")
                    self.partida.estado = "principal"


