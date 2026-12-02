import sqlite3

import pygame


class ConsultasController:
    LIMITE_PAGINA = 6

    def __init__(self, partida, vista, persistencia):
        self.partida = partida
        self.vista = vista
        self.persistencia = persistencia
        self.tablas = persistencia.listar_tablas_consulta()
        self.tabla = "partidas"
        self.filas = []
        self.desplazamiento = 0
        self.registro_seleccionado = None
        self.modo = "lista"
        self.confirmar_eliminar = False
        self.columnas = []
        self.campos = []
        self.valores = {}
        self.opciones_campos = {}
        self.campo_activo = 0
        self.posicion_cursor = 0
        self.error = ""
        self.detalle_desplazamiento = 0
        self.actualizar_lista()

    def actualizar_lista(self):
        try:
            self.filas = self.persistencia.consultar_tabla(
                self.tabla,
                self.LIMITE_PAGINA,
                self.desplazamiento,
            )
        except (ValueError, sqlite3.Error) as error:
            self.filas = []
            self.error = f"No se pudieron cargar los registros: {error}"
            return
        self.registro_seleccionado = None
        self.confirmar_eliminar = False
        self.error = ""

    def cambiar_tabla(self, tabla):
        if tabla not in {fila["nombre"] for fila in self.tablas}:
            self.error = "La sección seleccionada no está disponible."
            return
        self.tabla = tabla
        self.desplazamiento = 0
        self.actualizar_lista()

    def _abrir_formulario(self, editar):
        if self.tabla in self.persistencia.TABLAS_SOLO_LECTURA:
            self.error = "Esta sección se puede consultar, pero no editar."
            return
        if self.tabla == "enemigos" and not editar:
            self.error = "Selecciona un enemigo para editar su mentalidad."
            return
        try:
            self.columnas = [
                columna
                for columna in self.persistencia.columnas_consulta(self.tabla)
                if columna["editable"]
            ]
            self.opciones_campos = {}
            for columna in self.columnas:
                opciones = self.persistencia.opciones_consulta(
                    self.tabla,
                    columna["nombre"],
                )
                if opciones:
                    self.opciones_campos[columna["nombre"]] = opciones
        except (ValueError, sqlite3.Error) as error:
            self.error = f"No se pudo preparar el formulario: {error}"
            return

        if not editar:
            campos_sin_opciones = [
                columna["nombre"]
                for columna in self.columnas
                if columna["obligatorio"]
                and columna["nombre"].endswith("_id")
                and columna["nombre"] not in self.opciones_campos
            ]
            if campos_sin_opciones:
                self.error = (
                    "Primero crea o selecciona los datos relacionados "
                    "necesarios para este registro."
                )
                return

        if editar:
            if self.registro_seleccionado is None:
                self.error = "Selecciona un registro antes de editar."
                return
            self.valores = {
                columna["nombre"]: (
                    str(self.registro_seleccionado[columna["nombre"]])
                    if self.registro_seleccionado.get(columna["nombre"]) is not None
                    else ""
                )
                for columna in self.columnas
            }
            self.modo = "formulario"
        else:
            self.registro_seleccionado = None
            self.valores = {columna["nombre"]: "" for columna in self.columnas}
            self.modo = "formulario"
            for nombre, opciones in self.opciones_campos.items():
                if opciones:
                    self.valores[nombre] = str(opciones[0]["valor"])
        for nombre, opciones in self.opciones_campos.items():
            if nombre in self.valores and opciones:
                valor_actual = str(self.valores[nombre])
                if not any(str(opcion["valor"]) == valor_actual for opcion in opciones):
                    self.valores[nombre] = str(opciones[0]["valor"])
        self.campo_activo = 0
        self.posicion_cursor = len(self.valores[self.columnas[0]["nombre"]]) if self.columnas else 0
        self.error = ""
        pygame.key.start_text_input()

    def etiqueta_opcion(self, nombre, valor):
        opciones = self.opciones_campos.get(nombre, ())
        return next(
            (
                opcion["etiqueta"]
                for opcion in opciones
                if str(opcion["valor"]) == str(valor)
            ),
            str(valor),
        )

    def _mover_opcion(self, nombre, direccion):
        opciones = self.opciones_campos.get(nombre, ())
        if not opciones:
            return
        indice_actual = next(
            (
                indice
                for indice, opcion in enumerate(opciones)
                if str(opcion["valor"]) == str(self.valores[nombre])
            ),
            0,
        )
        indice_siguiente = (indice_actual + direccion) % len(opciones)
        self.valores[nombre] = str(opciones[indice_siguiente]["valor"])

    def _guardar_formulario(self):
        try:
            if self.registro_seleccionado is None:
                self.persistencia.insertar_registro_consulta(
                    self.tabla,
                    self.valores,
                )
                self.desplazamiento = 0
            else:
                self.persistencia.actualizar_registro_consulta(
                    self.tabla,
                    self.registro_seleccionado["id"],
                    self.valores,
                )
            pygame.key.stop_text_input()
            self.modo = "lista"
            self.actualizar_lista()
            self.error = "Cambios guardados."
        except (ValueError, sqlite3.Error) as error:
            self.error = str(error)

    def _cancelar_formulario(self):
        pygame.key.stop_text_input()
        self.modo = "lista"
        self.error = ""

    def _eliminar_seleccionado(self):
        if self.tabla in self.persistencia.TABLAS_SOLO_LECTURA:
            self.error = "Esta sección se puede consultar, pero no eliminar."
            return
        if self.tabla == "enemigos":
            self.error = "Los enemigos no se pueden eliminar desde Consultas."
            return
        if self.registro_seleccionado is None:
            self.error = "Selecciona un registro antes de eliminar."
            return
        if not self.confirmar_eliminar:
            self.confirmar_eliminar = True
            self.error = "Vuelve a pulsar ELIMINAR para confirmar."
            return
        try:
            self.persistencia.eliminar_registro_consulta(
                self.tabla,
                self.registro_seleccionado["id"],
            )
            self.actualizar_lista()
            self.error = "Registro eliminado."
        except (ValueError, sqlite3.Error) as error:
            self.error = str(error)
            self.confirmar_eliminar = False

    def _mover_campo(self, direccion):
        if not self.columnas:
            return
        self.campo_activo = (
            self.campo_activo + direccion
        ) % len(self.columnas)
        nombre = self.columnas[self.campo_activo]["nombre"]
        self.posicion_cursor = len(self.valores[nombre])

    def procesar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False
                continue
            if self.modo == "formulario":
                self._procesar_evento_formulario(evento)
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    self.partida.estado = "inicio"
                elif evento.key == pygame.K_LEFT:
                    self.detalle_desplazamiento = max(
                        0, self.detalle_desplazamiento - 1
                    )
                elif evento.key == pygame.K_RIGHT:
                    self.detalle_desplazamiento += 1
                elif evento.key == pygame.K_RETURN and self.modo == "detalle":
                    self.modo = "lista"
            elif evento.type == pygame.MOUSEWHEEL and self.modo == "detalle":
                self.detalle_desplazamiento = max(
                    0, self.detalle_desplazamiento - evento.y
                )
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                self._procesar_clic(evento.pos)

    def _procesar_evento_formulario(self, evento):
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self._cancelar_formulario()
            elif evento.key == pygame.K_RETURN:
                self._guardar_formulario()
            elif evento.key == pygame.K_TAB:
                self._mover_campo(-1 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 1)
            else:
                nombre = self.columnas[self.campo_activo]["nombre"]
                if (
                    evento.key == pygame.K_a
                    and pygame.key.get_mods() & pygame.KMOD_CTRL
                ):
                    self.valores[nombre] = ""
                    self.posicion_cursor = 0
                elif nombre in self.opciones_campos:
                    if evento.key == pygame.K_LEFT:
                        self._mover_opcion(nombre, -1)
                    elif evento.key == pygame.K_RIGHT:
                        self._mover_opcion(nombre, 1)
                    return
                texto = self.valores[nombre]
                if evento.key == pygame.K_BACKSPACE and self.posicion_cursor > 0:
                    self.valores[nombre] = (
                        texto[: self.posicion_cursor - 1]
                        + texto[self.posicion_cursor :]
                    )
                    self.posicion_cursor -= 1
                elif evento.key == pygame.K_DELETE and self.posicion_cursor < len(texto):
                    self.valores[nombre] = (
                        texto[: self.posicion_cursor]
                        + texto[self.posicion_cursor + 1 :]
                    )
                elif evento.key == pygame.K_LEFT:
                    self.posicion_cursor = max(0, self.posicion_cursor - 1)
                elif evento.key == pygame.K_RIGHT:
                    self.posicion_cursor = min(len(texto), self.posicion_cursor + 1)
                elif evento.key == pygame.K_HOME:
                    self.posicion_cursor = 0
                elif evento.key == pygame.K_END:
                    self.posicion_cursor = len(texto)
        elif evento.type == pygame.TEXTINPUT:
            nombre = self.columnas[self.campo_activo]["nombre"]
            texto = self.valores[nombre]
            self.valores[nombre] = (
                texto[: self.posicion_cursor]
                + evento.text
                + texto[self.posicion_cursor :]
            )
            self.posicion_cursor += len(evento.text)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for indice, rect in enumerate(self.vista.rectangulos_campos):
                if rect.collidepoint(evento.pos):
                    self.campo_activo = indice
                    nombre = self.columnas[indice]["nombre"]
                    self.posicion_cursor = len(self.valores[nombre])
                    return
            if self.vista.btn_guardar.collidepoint(evento.pos):
                self._guardar_formulario()
            elif self.vista.btn_cancelar.collidepoint(evento.pos):
                self._cancelar_formulario()

    def _procesar_clic(self, posicion):
        if self.modo == "detalle":
            if self.vista.btn_detalle_volver.collidepoint(posicion):
                self.modo = "lista"
            elif self.vista.btn_detalle_editar.collidepoint(posicion):
                self._abrir_formulario(True)
            elif (
                self.tabla != "enemigos"
                and self.vista.btn_detalle_eliminar.collidepoint(posicion)
            ):
                self.modo = "lista"
                self._eliminar_seleccionado()
            return

        for tabla, rect in self.vista.rectangulos_tablas.items():
            if rect.collidepoint(posicion):
                self.cambiar_tabla(tabla)
                return
        for indice, rect in enumerate(self.vista.rectangulos_filas):
            if rect.collidepoint(posicion):
                self.registro_seleccionado = self.filas[indice]
                self.confirmar_eliminar = False
                self.error = ""
                self.modo = "detalle"
                self.detalle_desplazamiento = 0
                return

        if (
            self.tabla != "enemigos"
            and self.vista.btn_nuevo.collidepoint(posicion)
        ):
            self._abrir_formulario(False)
        elif self.vista.btn_editar.collidepoint(posicion):
            self._abrir_formulario(True)
        elif (
            self.tabla != "enemigos"
            and self.vista.btn_eliminar.collidepoint(posicion)
        ):
            self._eliminar_seleccionado()
        elif self.vista.btn_anterior.collidepoint(posicion):
            self.desplazamiento = max(
                0, self.desplazamiento - self.LIMITE_PAGINA
            )
            self.actualizar_lista()
        elif self.vista.btn_siguiente.collidepoint(posicion) and len(self.filas) == self.LIMITE_PAGINA:
            self.desplazamiento += self.LIMITE_PAGINA
            self.actualizar_lista()
        elif self.vista.btn_volver.collidepoint(posicion):
            self.partida.estado = "inicio"
