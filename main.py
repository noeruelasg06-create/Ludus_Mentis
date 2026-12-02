import pygame

from recursos.constantes import ANCHO, ALTO, FPS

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
from modelo.sqlite_repository import SQLiteRepository
from vista.consultas_vista import ConsultasVista
from controlador.consultas_controller import ConsultasController


def main():

    pygame.init()

    pantalla = pygame.display.set_mode((ANCHO, ALTO))

    pygame.display.set_caption("LUDUS MENTIS")

    reloj = pygame.time.Clock()


    recursos = GestorRecursos()
    estado_musical_actual = None
    partida = Partida()
    persistencia = SQLiteRepository.desde_entorno(partida.habitacion)
    personajes_dialogo = persistencia.listar_enemigos()
    economia = persistencia.cargar_economia()
    partida.dinero = economia["dinero"]
    partida.inventario.update(economia["inventario"])
    partida.controles = persistencia.cargar_controles()
    if persistencia:
        partida.habitacion = persistencia.habitacion_actual
    habitacion_guardada = partida.habitacion
    estado_anterior = partida.estado


    # aqui se crean los controladores y vistas para cada estado del juego
    # incio
    vista_inicio = InicioVista(pantalla, partida, recursos)
    controlador_inicio = InicioController(
        partida,
        vista_inicio,
        recursos,
        persistencia,
    )
    vista_consultas = ConsultasVista(pantalla, persistencia)
    controlador_consultas = ConsultasController(
        partida,
        vista_consultas,
        persistencia,
    )

    # juego
    # juego
    vista_principal = PrincipalVista(pantalla, partida, recursos)
    controlador_principal = PrincipalController(
        partida,
        vista_principal,
        recursos,
        persistencia,
    )

    # dialogo
    controlador_dialogo = DialogoController(partida, recursos, persistencia)
    vista_dialogo = DialogoVista(
        pantalla, partida, recursos, personajes_dialogo
    )

    # combate
    controlador_combate = CombateController(partida, recursos, persistencia)
    vista_combate = CombateVista(pantalla, partida, recursos)
    vista_combate.controlador = controlador_combate


    # Bucle principal
    while partida.activa:

        if partida.estado == "combate" and estado_anterior != "combate":
            controlador_combate.reiniciar_pelea()
            controlador_combate.evitar_ataques_aereos = getattr(
                partida,
                "combate_evitar_aereo",
                False,
            )
            if persistencia:
                enemigo_id = partida.dialogo_personaje_id or next(
                    personaje["codigo"] for personaje in personajes_dialogo
                )
                persistencia.iniciar_combate(
                    enemigo_id,
                    controlador_combate.difficulty,
                )
        estado_anterior = partida.estado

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
            controlador_dialogo.actualizar()
            vista_dialogo.dibujar()


        elif partida.estado == "combate":

            controlador_combate.procesar_eventos(eventos)
            controlador_combate.actualizar_movimiento()
            vista_combate.dibujar()

        elif partida.estado == "consultas":
            controlador_consultas.procesar_eventos(eventos)
            vista_consultas.dibujar(controlador_consultas)

        if persistencia and partida.habitacion != habitacion_guardada:
            persistencia.actualizar_habitacion(partida.habitacion)
            habitacion_guardada = partida.habitacion

        if partida.estado == "inicio":
            estado_musical = (
                "inicio" if vista_inicio.fase == "cargando" else "principal"
            )
        elif partida.estado in ("principal", "dialogo", "consultas"):
            estado_musical = "principal"
        elif partida.estado == "combate":
            estado_musical = "combate"
        else:
            estado_musical = None
        if estado_musical != estado_musical_actual:
            if estado_musical is None:
                recursos.detener_musica()
            else:
                recursos.reproducir_musica(estado_musical)
            estado_musical_actual = estado_musical

        pygame.display.flip()

        reloj.tick(FPS)


    if persistencia:
        persistencia.cerrar()
    pygame.quit()


if __name__ == "__main__":

    main()