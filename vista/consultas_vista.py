import pygame

from recursos.constantes import ETIQUETAS_CONTROLES

class ConsultasVista:
    def __init__(self, pantalla, persistencia):
        self.pantalla = pantalla
        self.persistencia = persistencia
        self.fuente = pygame.font.Font(None, 22)
        self.fuente_pequena = pygame.font.Font(None, 18)
        self.fuente_titulo = pygame.font.Font(None, 38)
        self.rectangulos_tablas = {}
        self.rectangulos_filas = []
        self.rectangulos_campos = []
        self.tablas = persistencia.listar_tablas_consulta()
        self.btn_nuevo = pygame.Rect(200, 465, 92, 40)
        self.btn_editar = pygame.Rect(298, 465, 92, 40)
        self.btn_eliminar = pygame.Rect(396, 465, 100, 40)
        self.btn_anterior = pygame.Rect(502, 465, 82, 40)
        self.btn_siguiente = pygame.Rect(590, 465, 82, 40)
        self.btn_volver = pygame.Rect(678, 465, 100, 40)
        self.btn_guardar = pygame.Rect(480, 515, 130, 42)
        self.btn_cancelar = pygame.Rect(620, 515, 130, 42)
        self.btn_detalle_editar = pygame.Rect(420, 520, 110, 42)
        self.btn_detalle_eliminar = pygame.Rect(540, 520, 110, 42)
        self.btn_detalle_volver = pygame.Rect(660, 520, 110, 42)

    def _texto(self, texto, x, y, color=(235, 239, 245), fuente=None):
        superficie = (fuente or self.fuente).render(str(texto), True, color)
        self.pantalla.blit(superficie, (x, y))
        return superficie

    def _boton(self, rect, texto, hover=False, activo=True):
        color = (75, 110, 150) if hover else (43, 53, 67)
        if not activo:
            color = (45, 45, 45)
        pygame.draw.rect(self.pantalla, color, rect, border_radius=6)
        pygame.draw.rect(self.pantalla, (115, 135, 155), rect, 1, border_radius=6)
        label = self.fuente_pequena.render(texto, True, (245, 245, 245))
        self.pantalla.blit(label, label.get_rect(center=rect.center))

    def dibujar(self, controlador):
        self.pantalla.fill((20, 25, 33))
        mouse = pygame.mouse.get_pos()
        self._texto("CONSULTAS A SQLITE", 28, 22, (120, 210, 255), self.fuente_titulo)
        self._texto(
            "Consulta partida, combate, tienda, inventario, saldo, recetas y controles.",
            30,
            66,
            (195, 205, 215),
            self.fuente_pequena,
        )

        if controlador.modo == "formulario":
            self._dibujar_formulario(controlador, mouse)
        elif controlador.modo == "detalle":
            self._dibujar_detalle(controlador, mouse)
        else:
            self._dibujar_lista(controlador, mouse)

    def _dibujar_lista(self, controlador, mouse):
        self.rectangulos_tablas = {}
        for indice, tabla in enumerate(self.tablas):
            rect = pygame.Rect(20, 118 + indice * 37, 164, 32)
            self.rectangulos_tablas[tabla["nombre"]] = rect
            activo = tabla["nombre"] == controlador.tabla
            self._boton(
                rect,
                tabla["etiqueta"],
                rect.collidepoint(mouse) or activo,
                activo=True,
            )

        etiqueta = next(
            fila["etiqueta"]
            for fila in self.tablas
            if fila["nombre"] == controlador.tabla
        )
        self._texto(etiqueta.upper(), 205, 106, (120, 210, 255), self.fuente)
        self._texto(
            f"Registros {controlador.desplazamiento + 1}"
            f"-{controlador.desplazamiento + len(controlador.filas)}",
            590,
            106,
            (185, 195, 205),
            self.fuente_pequena,
        )
        self.rectangulos_filas = []
        for indice, fila in enumerate(controlador.filas):
            rect = pygame.Rect(200, 132 + indice * 48, 578, 42)
            self.rectangulos_filas.append(rect)
            seleccionado = (
                controlador.registro_seleccionado is not None
                and fila["id"] == controlador.registro_seleccionado["id"]
            )
            pygame.draw.rect(
                self.pantalla,
                (55, 75, 95) if seleccionado or rect.collidepoint(mouse) else (35, 42, 52),
                rect,
                border_radius=5,
            )
            self._texto(
                self._truncar(fila["_resumen"], rect.width - 20, self.fuente_pequena),
                rect.x + 10,
                rect.y + 13,
                fuente=self.fuente_pequena,
            )

        solo_lectura = (
            controlador.tabla in controlador.persistencia.TABLAS_SOLO_LECTURA
        )
        solo_mentalidad = controlador.tabla == "enemigos"
        self._boton(
            self.btn_nuevo,
            "NUEVO",
            self.btn_nuevo.collidepoint(mouse),
            not solo_lectura and not solo_mentalidad,
        )
        self._boton(
            self.btn_editar,
            "EDITAR",
            self.btn_editar.collidepoint(mouse),
            controlador.registro_seleccionado is not None and not solo_lectura,
        )
        self._boton(
            self.btn_eliminar,
            "CONFIRMAR" if controlador.confirmar_eliminar else "ELIMINAR",
            self.btn_eliminar.collidepoint(mouse),
            controlador.registro_seleccionado is not None
            and not solo_lectura
            and not solo_mentalidad,
        )
        self._boton(
            self.btn_anterior,
            "ANTERIOR",
            self.btn_anterior.collidepoint(mouse),
            controlador.desplazamiento > 0,
        )
        self._boton(
            self.btn_siguiente,
            "SIGUIENTE",
            self.btn_siguiente.collidepoint(mouse),
            len(controlador.filas) == controlador.LIMITE_PAGINA,
        )
        self._boton(self.btn_volver, "AJUSTES", self.btn_volver.collidepoint(mouse))
        if controlador.error:
            color = (130, 255, 160) if controlador.error == "Cambios guardados." else (255, 150, 135)
            self._texto(controlador.error, 200, 520, color, self.fuente_pequena)
        elif not controlador.filas:
            self._texto(
                "No hay registros en esta sección todavía.",
                205,
                520,
                (170, 180, 190),
                self.fuente_pequena,
            )
        else:
            self._texto(
                "Pulsa una fila para consultar todos sus campos.",
                205,
                520,
                (170, 180, 190),
                self.fuente_pequena,
            )

    def _dibujar_detalle(self, controlador, mouse):
        registro = controlador.registro_seleccionado
        self._texto(
            registro["_resumen"],
            34,
            110,
            (120, 210, 255),
            self.fuente,
        )
        y = 148
        lineas = []
        for nombre, valor in registro.items():
            if nombre.startswith("_") or nombre.endswith("_id") or nombre == "id":
                continue
            if controlador.tabla == "controles" and nombre == "accion":
                valor = ETIQUETAS_CONTROLES.get(valor, valor)
            elif controlador.tabla == "controles" and nombre == "tecla":
                valor = pygame.key.name(valor).upper()
            texto = f"{nombre}: {valor}"
            lineas.extend(self._ajustar_texto(texto, 90))
        alto_linea = 23
        max_lineas = 14
        total = len(lineas)
        controlador.detalle_desplazamiento = min(
            controlador.detalle_desplazamiento,
            max(0, total - max_lineas),
        )
        for linea in lineas[
            controlador.detalle_desplazamiento :
            controlador.detalle_desplazamiento + max_lineas
        ]:
            self._texto(linea, 38, y, fuente=self.fuente_pequena)
            y += alto_linea
        self._texto(
            "Rueda/←/→ para desplazarte por los campos",
            38,
            472,
            (170, 180, 190),
            self.fuente_pequena,
        )
        solo_lectura = (
            controlador.tabla in controlador.persistencia.TABLAS_SOLO_LECTURA
        )
        self._boton(
            self.btn_detalle_editar,
            "EDITAR",
            self.btn_detalle_editar.collidepoint(mouse),
            controlador.registro_seleccionado is not None and not solo_lectura,
        )
        if not solo_lectura and controlador.tabla != "enemigos":
            self._boton(
                self.btn_detalle_eliminar,
                "CONFIRMAR" if controlador.confirmar_eliminar else "ELIMINAR",
                self.btn_detalle_eliminar.collidepoint(mouse),
            )
        self._boton(
            self.btn_detalle_volver,
            "VOLVER",
            self.btn_detalle_volver.collidepoint(mouse),
        )
        if controlador.error:
            self._texto(controlador.error, 38, 498, (255, 150, 135), self.fuente_pequena)

    def _ajustar_texto(self, texto, max_caracteres):
        palabras = str(texto).split()
        if not palabras:
            return [""]
        lineas = []
        actual = palabras[0]
        for palabra in palabras[1:]:
            if len(actual) + len(palabra) + 1 > max_caracteres:
                lineas.append(actual)
                actual = palabra
            else:
                actual += " " + palabra
        lineas.append(actual)
        return lineas

    @staticmethod
    def _truncar(texto, ancho, fuente):
        texto = str(texto)
        original = texto
        while texto and fuente.size(texto + "…")[0] > ancho:
            texto = texto[:-1]
        return texto + ("…" if len(texto) < len(original) else "")

    def _dibujar_formulario(self, controlador, mouse):
        operacion = "EDITAR" if controlador.registro_seleccionado else "NUEVO"
        if controlador.tabla == "enemigos":
            operacion = (
                f"EDITAR MENTALIDAD · "
                f"{controlador.registro_seleccionado['nombre'].upper()}"
            )
        self._texto(
            f"{operacion} REGISTRO · {controlador.tabla.upper()}",
            38,
            108,
            (120, 210, 255),
            self.fuente,
        )
        indicaciones = (
            "Ctrl+A: reemplazar mentalidad · Enter: guardar · Esc: cancelar"
            if controlador.tabla == "enemigos"
            else "Tab: campo · ←/→: opción · Enter: guardar · Esc: cancelar"
        )
        self._texto(
            indicaciones,
            38,
            136,
            (180, 190, 200),
            self.fuente_pequena,
        )
        self.rectangulos_campos = []
        for indice, columna in enumerate(controlador.columnas):
            y = 166 + indice * 48
            etiqueta = pygame.Rect(38, y, 190, 38)
            campo = pygame.Rect(234, y, 526, 38)
            self.rectangulos_campos.append(campo)
            nombre = columna["nombre"]
            obligatorio = " *" if columna["obligatorio"] else ""
            etiqueta_campo = (
                "Mentalidad del enemigo"
                if controlador.tabla == "enemigos" and nombre == "personalidad"
                else f"{nombre}{obligatorio}"
            )
            self._texto(
                etiqueta_campo,
                etiqueta.x,
                etiqueta.y + 11,
                (225, 230, 235),
                self.fuente_pequena,
            )
            pygame.draw.rect(
                self.pantalla,
                (48, 61, 76) if indice == controlador.campo_activo else (33, 40, 50),
                campo,
                border_radius=4,
            )
            pygame.draw.rect(self.pantalla, (105, 125, 145), campo, 1, border_radius=4)
            valor = controlador.valores[nombre]
            if nombre in controlador.opciones_campos:
                visible = "‹ " + controlador.etiqueta_opcion(nombre, valor) + " ›"
            else:
                disponible = max(1, (campo.width - 18) // 9)
                inicio = max(0, controlador.posicion_cursor - disponible + 1) if indice == controlador.campo_activo else max(0, len(valor) - disponible)
                visible = valor[inicio : inicio + disponible]
            texto_surface = self.fuente_pequena.render(visible, True, (245, 245, 245))
            self.pantalla.blit(texto_surface, (campo.x + 9, campo.y + 11))
            if indice == controlador.campo_activo and nombre not in controlador.opciones_campos:
                cursor_x = campo.x + 9 + self.fuente_pequena.size(
                    valor[inicio : controlador.posicion_cursor]
                )[0]
                pygame.draw.line(
                    self.pantalla,
                    (255, 255, 255),
                    (cursor_x, campo.y + 7),
                    (cursor_x, campo.bottom - 7),
                    1,
                )

        self.btn_guardar = pygame.Rect(480, 515, 130, 42)
        self.btn_cancelar = pygame.Rect(620, 515, 130, 42)
        self._boton(self.btn_guardar, "GUARDAR", self.btn_guardar.collidepoint(mouse))
        self._boton(self.btn_cancelar, "CANCELAR", self.btn_cancelar.collidepoint(mouse))
        if controlador.error:
            self._texto(controlador.error[:105], 38, 478, (255, 150, 135), self.fuente_pequena)
