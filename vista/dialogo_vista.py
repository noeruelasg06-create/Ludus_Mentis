import pygame

from recursos.constantes import (
    ALTO,
    ANCHO,
    AZUL,
    DIALOGO_AMARILLO,
    DIALOGO_ANIMACION_CURSOR_MS,
    DIALOGO_ANIMACION_ESPERA_MS,
    DIALOGO_AVISO_INFERIOR,
    DIALOGO_AVISO_MARGEN_DERECHO,
    DIALOGO_BLANCO,
    DIALOGO_CAJA_ALTO,
    DIALOGO_CAJA_BORDE,
    DIALOGO_CAJA_AVISO_Y,
    DIALOGO_CAJA_MARGEN_INFERIOR,
    DIALOGO_CAJA_MARGEN_TEXTO,
    DIALOGO_CAJA_TEXTO_Y,
    DIALOGO_CAJA_TITULO_Y,
    DIALOGO_CAJA_X,
    DIALOGO_CARGA_ALTO,
    DIALOGO_CARGA_BORDE,
    DIALOGO_CARGA_PORCENTAJE_MARGEN,
    DIALOGO_CARGA_RELLENO_MARGEN,
    DIALOGO_CARGA_TEXTO_Y,
    DIALOGO_CARGA_X,
    DIALOGO_CARGA_Y,
    DIALOGO_CIAN,
    DIALOGO_CONCLUSION_AVISO_MARGEN,
    DIALOGO_CHAT_ERROR_Y,
    DIALOGO_CHAT_PENSANDO_Y,
    DIALOGO_CURSOR_ESTADOS,
    DIALOGO_ESTADISTICA_MAXIMA,
    DIALOGO_PUNTOS_CICLO,
    DIALOGO_FONDO_INPUT,
    DIALOGO_FONT_PEQUENO,
    DIALOGO_FONT_TEXTO,
    DIALOGO_FONT_TITULO,
    DIALOGO_GRIS,
    DIALOGO_HUD_ALTO,
    DIALOGO_HUD_BORDE,
    DIALOGO_HUD_BARRA_ANCHO,
    DIALOGO_HUD_BARRA_ALTO,
    DIALOGO_HUD_BARRA_RELLENO_ALTO,
    DIALOGO_HUD_BARRA_RELLENO_ANCHO,
    DIALOGO_HUD_BARRA_RELLENO_X,
    DIALOGO_HUD_BARRA_RELLENO_Y,
    DIALOGO_HUD_BARRA_X,
    DIALOGO_HUD_CONF_X,
    DIALOGO_HUD_MARGEN_DERECHO,
    DIALOGO_HUD_MIEDO_X,
    DIALOGO_HUD_TEXTO_X,
    DIALOGO_HUD_TEXTO_Y1,
    DIALOGO_HUD_TEXTO_Y2,
    DIALOGO_HUD_TEXTO_Y3,
    DIALOGO_HUD_TOTAL_MARGEN,
    DIALOGO_HUD_X,
    DIALOGO_HUD_Y,
    DIALOGO_INPUT_ALTO,
    DIALOGO_INPUT_BORDE,
    DIALOGO_INPUT_MARGEN,
    DIALOGO_INPUT_TEXTO_MARGEN,
    DIALOGO_INPUT_TEXTO_Y,
    DIALOGO_INPUT_Y_OFFSET,
    DIALOGO_LINEA_ALTO,
    DIALOGO_MORADO,
    DIALOGO_PANEL_ALPHA,
    DIALOGO_SELECTOR_DESPLAZAMIENTO_Y,
    DIALOGO_BARRA_BORDE,
    DIALOGO_ROJO,
    DIALOGO_SELECTOR_OPCION_1_Y,
    DIALOGO_SELECTOR_OPCION_2_Y,
    DIALOGO_SELECTOR_SELECCION_X,
    DIALOGO_SELECTOR_INSTRUCCION_Y,
    DIALOGO_TITULO_INSTRUCCION_Y_OFFSET,
    DIALOGO_TURNOS_MAXIMOS,
    DIALOGO_UMBRAL_PERSUASION,
    DIALOGO_VERDE,
    DIALOGO_VELOCIDAD_TEXTO,
    NEGRO,
)

# Nivel de transparencia de la caja inferior (0 = invisible, 255 = opaco)
ALPHA_CAJA_INFERIOR = 135
ALPHA_INPUT_INFERIOR = 175


class DialogoVista:
    def __init__(self, pantalla, partida, recursos, personajes):
        self.pantalla = pantalla
        self.partida = partida
        self.personajes = personajes
        self.fondo = recursos.fondo_3
        self.fondos_enemigos = getattr(recursos, "fondos_enemigos", {})
        self.titulo = pygame.font.Font(None, DIALOGO_FONT_TITULO)
        self.texto = pygame.font.Font(None, DIALOGO_FONT_TEXTO)
        self.pequeno = pygame.font.Font(None, DIALOGO_FONT_PEQUENO)

    def _partir_palabra_larga(self, palabra, max_ancho):
        trozos = []
        actual = ""
        for caracter in palabra:
            if self.texto.size(actual + caracter)[0] <= max_ancho:
                actual += caracter
            else:
                if actual:
                    trozos.append(actual)
                actual = caracter
        if actual:
            trozos.append(actual)
        return trozos or [palabra]

    def _envolver_lineas(self, texto, max_ancho):
        lineas = []
        parrafos = texto.splitlines() if texto else [""]

        for parrafo in parrafos:
            palabras = parrafo.split(" ")
            linea_actual = ""

            for palabra in palabras:
                if not palabra:
                    continue

                if self.texto.size(palabra)[0] > max_ancho:
                    if linea_actual:
                        lineas.append(linea_actual.rstrip())
                        linea_actual = ""
                    trozos = self._partir_palabra_larga(palabra, max_ancho)
                    lineas.extend(trozos[:-1])
                    linea_actual = f"{trozos[-1]} "
                    continue

                prueba = f"{linea_actual}{palabra} "
                if self.texto.size(prueba)[0] <= max_ancho:
                    linea_actual = prueba
                else:
                    if linea_actual:
                        lineas.append(linea_actual.rstrip())
                    linea_actual = f"{palabra} "

            if linea_actual:
                lineas.append(linea_actual.rstrip())
            elif not parrafo:
                lineas.append("")

        return lineas

    def dibujar_texto_multilinea(
        self, texto, x, y, max_ancho, color, max_lineas=None
    ):
        lineas = self._envolver_lineas(texto, max_ancho)

        if max_lineas is not None and len(lineas) > max_lineas:
            lineas = lineas[:max_lineas]
            ultima = lineas[-1].rstrip()
            while ultima and self.texto.size(f"{ultima}...")[0] > max_ancho:
                ultima = ultima[:-1].rstrip()
            lineas[-1] = f"{ultima}..."

        for indice, linea in enumerate(lineas):
            superficie = self.texto.render(linea, True, color)
            self.pantalla.blit(
                superficie, (x, y + indice * DIALOGO_LINEA_ALTO)
            )

    def dibujar_texto_con_scroll(
        self,
        texto,
        x,
        y,
        max_ancho,
        color,
        max_lineas,
        escribiendo=False,
        texto_completo=None,
    ):
        ancho_barra = 8
        margen_barra = 10
        ancho_texto = max_ancho - ancho_barra - margen_barra

        if texto_completo is not None:
            lineas_totales = self._envolver_lineas(texto_completo, ancho_texto)
            lineas = []
            restantes = len(texto)
            for linea in lineas_totales:
                if restantes <= 0:
                    break
                lineas.append(linea[:restantes])
                restantes -= len(linea) + 1
        else:
            lineas = self._envolver_lineas(texto, ancho_texto)

        total_lineas = len(lineas)
        scroll_max = max(0, total_lineas - max_lineas)
        self.partida.dialogo_scroll_max = scroll_max

        if escribiendo:
            self.partida.dialogo_scroll = scroll_max
        else:
            scroll_actual = getattr(self.partida, "dialogo_scroll", 0)
            self.partida.dialogo_scroll = max(
                0, min(scroll_max, scroll_actual)
            )

        inicio = getattr(self.partida, "dialogo_scroll", 0)
        visibles = lineas[inicio : inicio + max_lineas]

        clip_anterior = self.pantalla.get_clip()
        alto_area = (
            (max_lineas - 1) * DIALOGO_LINEA_ALTO + self.texto.get_linesize()
        )
        self.pantalla.set_clip(pygame.Rect(x, y, max_ancho, alto_area))

        for indice, linea in enumerate(visibles):
            superficie = self.texto.render(linea, True, color)
            self.pantalla.blit(
                superficie, (x, y + indice * DIALOGO_LINEA_ALTO)
            )

        self.pantalla.set_clip(clip_anterior)

        if scroll_max > 0:
            pista_x = x + max_ancho - ancho_barra
            pista_alto = alto_area
            pygame.draw.rect(
                self.pantalla,
                DIALOGO_GRIS,
                (pista_x, y, ancho_barra, pista_alto),
                border_radius=4,
            )
            thumb_alto = max(
                18, int(pista_alto * (max_lineas / total_lineas))
            )
            recorrido = pista_alto - thumb_alto
            thumb_y = y + int((inicio / scroll_max) * recorrido)
            pygame.draw.rect(
                self.pantalla,
                DIALOGO_CIAN,
                (pista_x, thumb_y, ancho_barra, thumb_alto),
                border_radius=4,
            )

    def dibujar_hud_emocional(self):
        hud_ancho = ANCHO - DIALOGO_HUD_MARGEN_DERECHO * 2
        panel = pygame.Surface((hud_ancho, DIALOGO_HUD_ALTO))
        panel.set_alpha(DIALOGO_PANEL_ALPHA)
        panel.fill(NEGRO)
        self.pantalla.blit(panel, (DIALOGO_HUD_X, DIALOGO_HUD_Y))
        pygame.draw.rect(
            self.pantalla,
            DIALOGO_CIAN,
            (DIALOGO_HUD_X, DIALOGO_HUD_Y, hud_ancho, DIALOGO_HUD_ALTO),
            DIALOGO_HUD_BORDE,
        )

        rasgo_corto = self.partida.dialogo_personalidad.partition(".")[0].strip()
        texto_1 = (
            f"ADVERSARIO: {self.partida.dialogo_enemigo} | "
            f"Rasgo: {rasgo_corto}"
        )
        max_ancho_hud = hud_ancho - DIALOGO_HUD_TEXTO_X * 2
        if self.pequeno.size(texto_1)[0] > max_ancho_hud:
            while (
                len(texto_1) > 3
                and self.pequeno.size(f"{texto_1}...")[0] > max_ancho_hud
            ):
                texto_1 = texto_1[:-1].rstrip()
            texto_1 = f"{texto_1}..."

        texto_2 = (
            f"EMOCIÓN: {self.partida.dialogo_emocion.upper()} "
            f"(Turno {self.partida.dialogo_turnos}/"
            f"{self.partida.dialogo_max_turnos})"
        )
        self.pantalla.blit(
            self.pequeno.render(texto_1, True, DIALOGO_BLANCO),
            (
                DIALOGO_HUD_X + DIALOGO_HUD_TEXTO_X,
                DIALOGO_HUD_Y + DIALOGO_HUD_TEXTO_Y1,
            ),
        )
        self.pantalla.blit(
            self.pequeno.render(texto_2, True, DIALOGO_AMARILLO),
            (
                DIALOGO_HUD_X + DIALOGO_HUD_TEXTO_X,
                DIALOGO_HUD_Y + DIALOGO_HUD_TEXTO_Y2,
            ),
        )

        confianza = self.partida.dialogo_confianza
        miedo = self.partida.dialogo_miedo
        suma = confianza + miedo
        confianza_y = DIALOGO_HUD_Y + DIALOGO_HUD_TEXTO_Y3
        miedo_x = DIALOGO_HUD_X + DIALOGO_HUD_MIEDO_X
        barra_x = DIALOGO_HUD_X + DIALOGO_HUD_BARRA_X

        self.pantalla.blit(
            self.pequeno.render(f"Confianza: {confianza}", True, DIALOGO_VERDE),
            (DIALOGO_HUD_X + DIALOGO_HUD_TEXTO_X, confianza_y),
        )
        self._dibujar_barra(
            DIALOGO_HUD_X + DIALOGO_HUD_CONF_X,
            confianza_y,
            confianza,
            DIALOGO_VERDE,
        )
        self.pantalla.blit(
            self.pequeno.render(f"Miedo: {miedo}", True, DIALOGO_MORADO),
            (miedo_x, confianza_y),
        )
        self._dibujar_barra(barra_x, confianza_y, miedo, DIALOGO_MORADO)

        color_total = (
            DIALOGO_VERDE if suma >= DIALOGO_UMBRAL_PERSUASION else DIALOGO_CIAN
        )
        texto_total = self.pequeno.render(
            f"Persuasión: {suma}/{DIALOGO_ESTADISTICA_MAXIMA}",
            True,
            color_total,
        )
        self.pantalla.blit(
            texto_total,
            (
                DIALOGO_HUD_X + hud_ancho - DIALOGO_HUD_TOTAL_MARGEN,
                confianza_y,
            ),
        )

    def _dibujar_barra(self, x, y, valor, color):
        pygame.draw.rect(
            self.pantalla,
            DIALOGO_GRIS,
            (x, y, DIALOGO_HUD_BARRA_ANCHO, DIALOGO_HUD_BARRA_ALTO),
            DIALOGO_BARRA_BORDE,
        )
        relleno_ancho = max(
            0,
            int(
                (valor / DIALOGO_ESTADISTICA_MAXIMA)
                * DIALOGO_HUD_BARRA_RELLENO_ANCHO
            ),
        )
        pygame.draw.rect(
            self.pantalla,
            color,
            (
                x + DIALOGO_HUD_BARRA_RELLENO_X,
                y + DIALOGO_HUD_BARRA_RELLENO_Y,
                relleno_ancho,
                DIALOGO_HUD_BARRA_RELLENO_ALTO,
            ),
        )

    def dibujar(self):
        fase = getattr(self.partida, "dialogo_fase", "selector")
        codigo_enemigo = getattr(self.partida, "dialogo_personaje_id", "")
        if fase == "selector" and self.personajes:
            indice = max(
                0,
                min(
                    len(self.personajes) - 1,
                    self.partida.dialogo_seleccion,
                ),
            )
            codigo_enemigo = self.personajes[indice]["codigo"]
        fondo = self.fondos_enemigos.get(codigo_enemigo, self.fondo)
        self.pantalla.blit(fondo, (0, 0))

        if fase in ("chat", "conclusion"):
            self.dibujar_hud_emocional()

        caja_y = ALTO - DIALOGO_CAJA_MARGEN_INFERIOR - DIALOGO_CAJA_ALTO
        if fase == "selector":
            caja_y += DIALOGO_SELECTOR_DESPLAZAMIENTO_Y
        caja_ancho = ANCHO - DIALOGO_CAJA_X * 2

        # Caja inferior semitransparente para dejar ver al enemigo y el fondo
        caja = pygame.Surface((caja_ancho, DIALOGO_CAJA_ALTO), pygame.SRCALPHA)
        caja.fill((NEGRO[0], NEGRO[1], NEGRO[2], ALPHA_CAJA_INFERIOR))
        self.pantalla.blit(caja, (DIALOGO_CAJA_X, caja_y))
        pygame.draw.rect(
            self.pantalla,
            AZUL,
            (DIALOGO_CAJA_X, caja_y, caja_ancho, DIALOGO_CAJA_ALTO),
            DIALOGO_CAJA_BORDE,
        )

        if fase == "selector":
            self._dibujar_selector(caja_y)
        elif fase == "instrucciones":
            self._dibujar_instrucciones(caja_y, caja_ancho)
        elif fase == "chat":
            self._dibujar_chat(caja_y, caja_ancho)
        elif fase == "conclusion":
            self._dibujar_conclusion(caja_y, caja_ancho)
        elif fase == "cargando":
            self._dibujar_carga(caja_y, caja_ancho)

    def _dibujar_selector(self, caja_y):
        x = DIALOGO_CAJA_X + DIALOGO_CAJA_MARGEN_TEXTO
        y = caja_y + DIALOGO_CAJA_TITULO_Y
        self.pantalla.blit(
            self.titulo.render("SELECCIONA TU ADVERSARIO", True, DIALOGO_BLANCO),
            (x, y),
        )
        colores = (DIALOGO_VERDE, DIALOGO_MORADO)
        alturas = (DIALOGO_SELECTOR_OPCION_1_Y, DIALOGO_SELECTOR_OPCION_2_Y)
        for indice, personaje in enumerate(self.personajes):
            seleccionado = indice == self.partida.dialogo_seleccion
            marcador = "> " if seleccionado else "  "
            rasgo = personaje["personalidad"].partition(".")[0]
            nombre = {
                "centinela_alfa": "Lancer",
                "espectro_mental": "Spectro",
            }.get(personaje["codigo"], personaje["nombre"])
            etiqueta = f"{marcador}{nombre} - {rasgo}"
            color = DIALOGO_AMARILLO if seleccionado else colores[indice]
            texto = self.texto.render(etiqueta, True, color)
            self.pantalla.blit(
                texto,
                (
                    x - DIALOGO_SELECTOR_SELECCION_X,
                    caja_y + alturas[indice],
                ),
            )
        instruccion = self.pequeno.render(
            "[FLECHA ARRIBA/ABAJO] Elegir  |  [ENTER] Confirmar",
            True,
            DIALOGO_BLANCO,
        )
        self.pantalla.blit(
            instruccion,
            (
                x,
                caja_y + DIALOGO_SELECTOR_INSTRUCCION_Y,
            ),
        )

    def _dibujar_instrucciones(self, caja_y, caja_ancho):
        x = DIALOGO_CAJA_X + DIALOGO_CAJA_MARGEN_TEXTO
        self.pantalla.blit(
            self.titulo.render("OBJETIVO DE NEGOCIACIÓN", True, DIALOGO_AMARILLO),
            (
                x,
                caja_y
                + DIALOGO_CAJA_TITULO_Y
                - DIALOGO_TITULO_INSTRUCCION_Y_OFFSET,
            ),
        )
        mensaje = (
            f"Habla con {self.partida.dialogo_enemigo} e intenta persuadirlo. "
            "La negociación puede cambiar su confianza o miedo; si no lo "
            f"convences en {DIALOGO_TURNOS_MAXIMOS} turnos, comenzará el combate."
        )
        texto_y = caja_y + DIALOGO_CAJA_TEXTO_Y
        limite_y = caja_y + DIALOGO_CAJA_ALTO - DIALOGO_CAJA_AVISO_Y - 8
        max_lineas = max(1, (limite_y - texto_y) // DIALOGO_LINEA_ALTO)

        self.dibujar_texto_multilinea(
            mensaje,
            x,
            texto_y,
            caja_ancho - DIALOGO_CAJA_MARGEN_TEXTO * 2,
            DIALOGO_BLANCO,
            max_lineas=max_lineas,
        )
        self.pantalla.blit(
            self.pequeno.render(
                "Presiona [ENTER] para iniciar la conversación  |  [F2] Saltar",
                True,
                DIALOGO_VERDE,
            ),
            (x, caja_y + DIALOGO_CAJA_ALTO - DIALOGO_CAJA_AVISO_Y),
        )

    def _dibujar_chat(self, caja_y, caja_ancho):
        x = DIALOGO_CAJA_X + DIALOGO_INPUT_MARGEN
        max_ancho = caja_ancho - DIALOGO_INPUT_MARGEN * 2
        input_y = caja_y + DIALOGO_CAJA_ALTO - DIALOGO_INPUT_Y_OFFSET
        aviso_y = caja_y + DIALOGO_CAJA_ALTO - DIALOGO_AVISO_INFERIOR

        if self.partida.dialogo_pensando:
            puntos = "." * (
                (pygame.time.get_ticks() // DIALOGO_ANIMACION_ESPERA_MS)
                % DIALOGO_PUNTOS_CICLO
            )
            estado = self.texto.render(
                f"El enemigo está pensando{puntos}", True, DIALOGO_CIAN
            )
            self.pantalla.blit(estado, (x, caja_y + DIALOGO_CHAT_PENSANDO_Y))
        else:
            escribiendo = (
                self.partida.dialogo_letras < len(self.partida.dialogo_texto_ia)
            )
            if escribiendo:
                self.partida.dialogo_letras += DIALOGO_VELOCIDAD_TEXTO
            texto_visible = self.partida.dialogo_texto_ia[
                : int(self.partida.dialogo_letras)
            ]

            texto_y = caja_y + DIALOGO_CAJA_MARGEN_TEXTO
            limite_inferior_texto = aviso_y - 6
            espacio_vertical = max(
                self.texto.get_linesize(), limite_inferior_texto - texto_y
            )
            max_lineas_seguro = max(
                1,
                1
                + (espacio_vertical - self.texto.get_linesize())
                // DIALOGO_LINEA_ALTO,
            )

            self.dibujar_texto_con_scroll(
                texto_visible,
                x,
                texto_y,
                max_ancho,
                DIALOGO_BLANCO,
                max_lineas_seguro,
                escribiendo=escribiendo,
                texto_completo=self.partida.dialogo_texto_ia,
            )

            if (
                self.partida.dialogo_afectado is not None
                and not self.partida.dialogo_error
            ):
                afecto = (
                    "El mensaje afectó al personaje."
                    if self.partida.dialogo_afectado
                    else "El mensaje no afectó al personaje."
                )
                self.pantalla.blit(
                    self.pequeno.render(afecto, True, DIALOGO_AMARILLO),
                    (x, aviso_y),
                )

        if self.partida.dialogo_error:
            error_y = caja_y + DIALOGO_CHAT_ERROR_Y
            max_lineas_error = max(
                1, (aviso_y - error_y - 4) // DIALOGO_LINEA_ALTO
            )
            self.dibujar_texto_multilinea(
                self.partida.dialogo_error,
                x,
                error_y,
                max_ancho,
                DIALOGO_ROJO,
                max_lineas=max_lineas_error,
            )

        texto_ayuda = (
            "[RUEDA / ARRIBA-ABAJO] Scroll  |  [ENTER] Enviar  |  [TAB] Ir al combate"
            if getattr(self.partida, "dialogo_scroll_max", 0) > 0
            else "[ENTER] Enviar  |  [TAB] Ir al combate"
        )
        aviso = self.pequeno.render(texto_ayuda, True, DIALOGO_GRIS)
        aviso_x = (
            DIALOGO_CAJA_X
            + caja_ancho
            - aviso.get_width()
            - DIALOGO_AVISO_MARGEN_DERECHO
        )
        self.pantalla.blit(aviso, (aviso_x, aviso_y))

        input_ancho = caja_ancho - DIALOGO_INPUT_MARGEN * 2
        input_rect = pygame.Rect(x, input_y, input_ancho, DIALOGO_INPUT_ALTO)

        # Fondo semitransparente para la barra donde escribe el jugador
        superficie_input = pygame.Surface(
            (input_ancho, DIALOGO_INPUT_ALTO), pygame.SRCALPHA
        )
        superficie_input.fill(
            (
                DIALOGO_FONDO_INPUT[0],
                DIALOGO_FONDO_INPUT[1],
                DIALOGO_FONDO_INPUT[2],
                ALPHA_INPUT_INFERIOR,
            )
        )
        self.pantalla.blit(superficie_input, (x, input_y))
        pygame.draw.rect(
            self.pantalla, DIALOGO_AMARILLO, input_rect, DIALOGO_INPUT_BORDE
        )
        cursor = (
            "|"
            if (
                pygame.time.get_ticks() // DIALOGO_ANIMACION_CURSOR_MS
            ) % DIALOGO_CURSOR_ESTADOS == 0
            else ""
        )

        texto_input = f"Tú > {self.partida.dialogo_input}{cursor}"
        ancho_disponible_input = input_ancho - DIALOGO_INPUT_TEXTO_MARGEN * 2
        while (
            len(texto_input) > 5
            and self.texto.size(texto_input)[0] > ancho_disponible_input
        ):
            texto_input = f"Tú > ...{texto_input[6:]}"

        clip_anterior = self.pantalla.get_clip()
        self.pantalla.set_clip(
            pygame.Rect(
                x + DIALOGO_INPUT_TEXTO_MARGEN,
                input_y,
                ancho_disponible_input,
                DIALOGO_INPUT_ALTO,
            )
        )
        entrada = self.texto.render(texto_input, True, DIALOGO_AMARILLO)
        self.pantalla.blit(
            entrada,
            (
                x + DIALOGO_INPUT_TEXTO_MARGEN,
                input_y + DIALOGO_INPUT_TEXTO_Y,
            ),
        )
        self.pantalla.set_clip(clip_anterior)

    def _dibujar_conclusion(self, caja_y, caja_ancho):
        color = (
            DIALOGO_VERDE
            if self.partida.dialogo_resultado == "victoria"
            else DIALOGO_ROJO
        )
        texto_y = caja_y + DIALOGO_CAJA_MARGEN_TEXTO
        limite_y = caja_y + DIALOGO_CAJA_ALTO - DIALOGO_CAJA_AVISO_Y - 8
        max_lineas = max(1, (limite_y - texto_y) // DIALOGO_LINEA_ALTO)

        self.dibujar_texto_multilinea(
            self.partida.dialogo_texto_ia,
            DIALOGO_CAJA_X + DIALOGO_INPUT_MARGEN,
            texto_y,
            caja_ancho - DIALOGO_INPUT_MARGEN * 2,
            color,
            max_lineas=max_lineas,
        )
        aviso = self.pequeno.render(
            "Presiona [ENTER] para continuar", True, DIALOGO_BLANCO
        )
        self.pantalla.blit(
            aviso,
            (
                DIALOGO_CAJA_X + caja_ancho - DIALOGO_CONCLUSION_AVISO_MARGEN,
                caja_y + DIALOGO_CAJA_ALTO - DIALOGO_CAJA_AVISO_Y,
            ),
        )

    def _dibujar_carga(self, caja_y, caja_ancho):
        es_victoria = self.partida.dialogo_resultado == "victoria"
        titulo = (
            "REGISTRANDO VICTORIA PACÍFICA..."
            if es_victoria
            else "INICIANDO ARENA DE COMBATE..."
        )
        self.pantalla.blit(
            self.titulo.render(titulo, True, DIALOGO_BLANCO),
            (
                DIALOGO_CAJA_X + DIALOGO_INPUT_MARGEN,
                caja_y + DIALOGO_CARGA_TEXTO_Y,
            ),
        )

        barra_x = DIALOGO_CAJA_X + DIALOGO_CARGA_X
        barra_y = caja_y + DIALOGO_CARGA_Y
        barra_ancho = caja_ancho - DIALOGO_CARGA_X * 2
        pygame.draw.rect(
            self.pantalla,
            DIALOGO_GRIS,
            (barra_x, barra_y, barra_ancho, DIALOGO_CARGA_ALTO),
            DIALOGO_CARGA_BORDE,
        )
        progreso = min(
            self.partida.dialogo_carga, DIALOGO_ESTADISTICA_MAXIMA
        )
        relleno_ancho = max(
            0,
            int(
                (progreso / DIALOGO_ESTADISTICA_MAXIMA)
                * (barra_ancho - DIALOGO_CARGA_RELLENO_MARGEN * 2)
            ),
        )
        pygame.draw.rect(
            self.pantalla,
            DIALOGO_VERDE,
            (
                barra_x + DIALOGO_CARGA_RELLENO_MARGEN,
                barra_y + DIALOGO_CARGA_RELLENO_MARGEN,
                relleno_ancho,
                DIALOGO_CARGA_ALTO - DIALOGO_CARGA_RELLENO_MARGEN * 2,
            ),
        )
        porcentaje = self.pequeno.render(
            f"{int(progreso)}%", True, DIALOGO_BLANCO
        )
        self.pantalla.blit(
            porcentaje,
            (
                barra_x + barra_ancho // 2 - DIALOGO_CARGA_PORCENTAJE_MARGEN,
                barra_y + 7,
            ),
        )