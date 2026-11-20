import pygame

from recursos.constantes import ANCHO, ALTO, FPS, FONDO

from modelo.partida import Partida

from vista.juegovista import JuegoView

from controlador.juego_controlador import JuegoController

from recursos.gestor import GestorRecursos



def main():

    pygame.init()

    pantalla = pygame.display.set_mode((ANCHO, ALTO))

    pygame.display.set_caption("LUDUS MENTIS")

    reloj = pygame.time.Clock()


    recursos = GestorRecursos()


    partida = Partida()



    controlador = JuegoController(partida)

    vista = JuegoView(pantalla, partida, recursos)


        
    # Bucle principal
    while partida.activa:

        eventos = pygame.event.get()

        controlador.procesar_eventos(eventos)

        if not partida.activa:
            break

        controlador.actualizar()

        vista.dibujar()

        pygame.display.flip()

        reloj.tick(FPS)


    pygame.quit()


if __name__ == "__main__":

    main()