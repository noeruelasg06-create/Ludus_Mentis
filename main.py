import pygame

from recursos.constantes import ANCHO, ALTO, FPS, FONDO

from modelo.partida import Partida

from vista.inicio_vista import InicioVista

from controlador.inicio_controller import InicioController

from recursos.gestor import GestorRecursos

from vista.principal_vista import PrincipalVista

from controlador.principal_controller import PrincipalController

from vista.dialogo_vista import DialogoVista

from controlador.dialogo_controller import DialogoController

from vista.combate_vista import CombateVista

from controlador.combate_controller import CombateController


def main():

    pygame.init()

    pantalla = pygame.display.set_mode((ANCHO, ALTO))

    pygame.display.set_caption("LUDUS MENTIS")

    reloj = pygame.time.Clock()


    recursos = GestorRecursos()

    partida = Partida()


    # aqui se crean los controladores y vistas para cada estado del juego
    # incio
    controlador_inicio = InicioController(partida)
    vista_inicio = InicioVista(pantalla, partida, recursos)
    controlador_inicio.vista = vista_inicio

    # juego
    # juego
    controlador_principal = PrincipalController(partida)
    vista_principal = PrincipalVista(pantalla, partida, recursos)
    controlador_principal.vista = vista_principal

    # dialogo
    controlador_dialogo = DialogoController(partida)
    vista_dialogo = DialogoVista(pantalla, partida, recursos)

    # combate
    controlador_combate = CombateController(partida)
    vista_combate = CombateVista(pantalla, partida, recursos)


    # Bucle principal
    while partida.activa:

        eventos = pygame.event.get()

        # aqui se controlan las ventanas y se dibujan las vistas correspondientes

        if partida.estado == "inicio":

            controlador_inicio.procesar_eventos(eventos)
            vista_inicio.dibujar()


        elif partida.estado == "principal":

            controlador_principal.procesar_eventos(eventos)
            vista_principal.dibujar()
            vista_principal.actualizar()


        elif partida.estado == "dialogo":

            controlador_dialogo.procesar_eventos(eventos)
            vista_dialogo.dibujar()


        elif partida.estado == "combate":

            controlador_combate.procesar_eventos(eventos)
            vista_combate.dibujar()


        pygame.display.flip()

        reloj.tick(FPS)


    pygame.quit()


if __name__ == "__main__":

    main()