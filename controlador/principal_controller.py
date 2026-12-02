import sqlite3

import pygame


class PrincipalController:

    def __init__(self, partida, vista=None, recursos=None, persistencia=None):

        self.partida = partida
        self.vista = vista
        self.recursos = recursos
        self.persistencia = persistencia
        self.herramienta_arrastrada = None

    def _cargar_economia(self, economia):
        self.partida.dinero = economia["dinero"]
        self.partida.inventario.update(economia["inventario"])

    def reproducir_efecto(self, nombre="boton"):
        if self.recursos:
            self.recursos.reproducir_efecto(nombre)

    def procesar_eventos(self, eventos):
        if self.herramienta_arrastrada and self.partida.habitacion != "bano":
            self._terminar_arrastre()

        for evento in eventos:

            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    if self.vista and self.vista.modal:
                        self.reproducir_efecto("cancelar")
                        self.vista.cerrar_modal()
                    else:
                        self.reproducir_efecto("cancelar")
                        self._terminar_arrastre()
                        self.partida.estado = "inicio"

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if self.vista:
                    pos = evento.pos
                    if self.vista.modal:
                        self._procesar_evento_modal(pos)
                        continue

                    herramienta = self.vista.iniciar_arrastre(pos)
                    if herramienta:
                        self.herramienta_arrastrada = herramienta
                        self._procesar_interaccion_herramienta()
                        continue

                    if self.vista.btn_menu.collidepoint(pos):
                        self.reproducir_efecto("cancelar")
                        self.partida.estado = "inicio"
                    elif self.vista.btn_salir.collidepoint(pos):
                        self.reproducir_efecto("cancelar")
                        self.partida.activa = False
                    else:
                        for habitacion, boton in self.vista.btn_habitaciones.items():
                            if boton.collidepoint(pos):
                                self.reproducir_efecto()
                                if (
                                    habitacion != "bano"
                                    and self.herramienta_arrastrada
                                ):
                                    self._terminar_arrastre()
                                self.partida.habitacion = habitacion
                                break
                        else:
                            self._procesar_accion(pos)

            elif evento.type == pygame.MOUSEMOTION and self.herramienta_arrastrada:
                if self.partida.habitacion != "bano":
                    self._terminar_arrastre()
                    continue
                self.vista.mover_herramienta(self.herramienta_arrastrada, evento.pos)
                self._procesar_interaccion_herramienta()

            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                self._terminar_arrastre()

    def _procesar_interaccion_herramienta(self):
        mascota = self.partida.mascota
        if self.herramienta_arrastrada == "jabon":
            posiciones = self.vista.manchas_tocadas_por_jabon(mascota.manchas)
            for posicion in posiciones:
                mascota.limpiar_mancha(posicion)
        elif self.herramienta_arrastrada == "ducha":
            if self.vista.ducha_sobre_mascota():
                mascota.enjuagar()

    def _terminar_arrastre(self):
        if self.herramienta_arrastrada and self.vista:
            self.vista.soltar_herramienta(self.herramienta_arrastrada)
        self.herramienta_arrastrada = None

    def _procesar_accion(self, pos):
        for nombre, boton in self.vista.btn_acciones.items():
            if boton.collidepoint(pos):
                if nombre == "Descansar":
                    self.reproducir_efecto("victoria")
                    if hasattr(self.vista, "iniciar_fundido_negro"):
                        self.vista.iniciar_fundido_negro()
                    self.partida.descansar()
                elif nombre == "Comprar":
                    self.reproducir_efecto()
                    self.vista.abrir_modal("tienda")
                elif nombre == "Cocinar":
                    self.reproducir_efecto()
                    self.vista.abrir_modal("recetas")
                elif nombre == "Comer":
                    self.reproducir_efecto()
                    self.vista.abrir_modal("comida")
                elif nombre == "Combatir":
                    if self.partida.vida == 0:
                        self.vista.mostrar_mensaje(
                            "No es posible combatir sin puntos de vida"
                        )
                    else:
                        self.reproducir_efecto("iniciar")
                        self.partida.estado = "dialogo"
                else:
                    self.reproducir_efecto()
                    getattr(self.partida, nombre.lower())()
                break

    def _procesar_evento_modal(self, posicion):
        accion = self.vista.accion_modal_en(posicion)
        if not accion:
            return

        nombre, item = accion
        self.reproducir_efecto(
            "cancelar" if nombre == "cerrar" else "boton"
        )
        if nombre == "cerrar":
            self.vista.cerrar_modal()
        elif nombre == "comprar":
            try:
                if self.persistencia:
                    economia = self.persistencia.comprar_articulo(item)
                    self._cargar_economia(economia)
                    compra_realizada = True
                else:
                    compra_realizada = self.partida.comprar_item(item)
                self.vista.mensaje_modal = (
                    "" if compra_realizada else "no tienes suficiente dinero"
                )
            except (ValueError, RuntimeError, sqlite3.Error) as error:
                self.vista.mensaje_modal = str(error)
        elif nombre == "crear_pay":
            try:
                if self.persistencia:
                    pay_creado, economia = self.persistencia.cocinar_receta(
                        "pay_manzana"
                    )
                    self._cargar_economia(economia)
                else:
                    pay_creado = self.partida.crear_pay_manzana()
                self.vista.mensaje_modal = (
                    "se ha creado 1 pay de manzana"
                    if pay_creado
                    else "no tienes los ingredientes suficientes"
                )
            except (ValueError, RuntimeError, sqlite3.Error) as error:
                self.vista.mensaje_modal = str(error)
        elif nombre == "comer":
            try:
                if self.persistencia:
                    comio, economia = self.persistencia.consumir_articulo(item)
                    self._cargar_economia(economia)
                    if comio:
                        self.partida.aplicar_efecto_consumible(item)
                    self.vista.mensaje_modal = (
                        "" if comio else "No tienes unidades de ese artículo."
                    )
                else:
                    comio = self.partida.comer_item(item)
                    self.vista.mensaje_modal = (
                        "" if comio else "No tienes unidades de ese artículo."
                    )
            except (ValueError, RuntimeError, sqlite3.Error) as error:
                self.vista.mensaje_modal = str(error)
