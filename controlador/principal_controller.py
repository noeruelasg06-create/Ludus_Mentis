import pygame


class PrincipalController:

    def __init__(self, partida, vista=None):

        self.partida = partida
        self.vista = vista

    def procesar_eventos(self, eventos):

        for evento in eventos:

            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    self.partida.estado = "inicio"

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if self.vista:
                    pos = evento.pos
                    if self.vista.btn_menu.collidepoint(pos):
                        self.partida.estado = "inicio"
                    elif self.vista.btn_salir.collidepoint(pos):
                        self.partida.activa = False
                    else:
                        for habitacion, boton in self.vista.btn_habitaciones.items():
                            if boton.collidepoint(pos):
                                self.partida.habitacion = habitacion
                                break
                        else:
                            self._procesar_accion(pos)

    def _procesar_accion(self, pos):
        acciones = {
            "Descansar": self.partida.descansar,
            "Comprar": self.partida.comprar,
            "Comer": self.partida.comer,
            "Cocinar": self.partida.cocinar,
            "Duchar": self.partida.duchar,
        }

        for nombre, boton in self.vista.btn_acciones.items():
            if boton.collidepoint(pos):
                if nombre == "Combatir":
                    self.partida.estado = "dialogo"
                else:
                    acciones[nombre]()
                break