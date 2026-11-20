import pygame
from recursos.constantes import ANCHO, ALTO, NEGRO, ROJO, AZUL

BLANCO = (255, 255, 255)
GRIS = (200, 200, 200)
VERDE = (50, 220, 100)
AMARILLO = (255, 220, 50)
CIAN = (0, 210, 255)
MORADO = (190, 90, 255)


class DialogoVista:

    def __init__(self, pantalla, partida, recursos):
        self.pantalla = pantalla
        self.partida = partida
        self.recursos = recursos
        self.fondo = recursos.fondo_3

        self.titulo = pygame.font.Font(None, 40)
        self.texto = pygame.font.Font(None, 26)
        self.pequeno = pygame.font.Font(None, 20)

    def dibujar_texto_multilinea(self, texto, x, y, max_ancho, color):
        palabras = texto.split(' ')
        lineas = []
        linea_actual = ""

        for palabra in palabras:
            prueba = linea_actual + palabra + " "
            if self.texto.size(prueba)[0] <= max_ancho:
                linea_actual = prueba
            else:
                lineas.append(linea_actual)
                linea_actual = palabra + " "
        lineas.append(linea_actual)

        for i, linea in enumerate(lineas):
            superficie = self.texto.render(linea, True, color)
            self.pantalla.blit(superficie, (x, y + i * 28))

    def dibujar_hud_emocional(self):
        hud_x, hud_y, hud_w, hud_h = 60, 25, ANCHO - 120, 95
        panel = pygame.Surface((hud_w, hud_h))
        panel.set_alpha(220)
        panel.fill(NEGRO)
        self.pantalla.blit(panel, (hud_x, hud_y))
        pygame.draw.rect(self.pantalla, CIAN, (hud_x, hud_y, hud_w, hud_h), 2)

        info1 = self.pequeno.render(f"ADVERSARIO: {self.partida.dialogo_enemigo} | Rasgo: {self.partida.dialogo_personalidad}", True, BLANCO)
        info2 = self.pequeno.render(f"EMOCIÓN ACTUAL: {self.partida.dialogo_emocion.upper()}   (Turno {self.partida.dialogo_turnos}/{self.partida.dialogo_max_turnos})", True, AMARILLO)
        self.pantalla.blit(info1, (hud_x + 15, hud_y + 12))
        self.pantalla.blit(info2, (hud_x + 15, hud_y + 35))

        conf = self.partida.dialogo_confianza
        miedo = self.partida.dialogo_miedo
        suma = conf + miedo

        lbl_conf = self.pequeno.render(f"Confianza: {conf}", True, VERDE)
        self.pantalla.blit(lbl_conf, (hud_x + 15, hud_y + 62))
        pygame.draw.rect(self.pantalla, GRIS, (hud_x + 115, hud_y + 62, 130, 14), 1)
        pygame.draw.rect(self.pantalla, VERDE, (hud_x + 117, hud_y + 64, int((conf / 100) * 126), 10))

        lbl_miedo = self.pequeno.render(f"Miedo: {miedo}", True, MORADO)
        self.pantalla.blit(lbl_miedo, (hud_x + 265, hud_y + 62))
        pygame.draw.rect(self.pantalla, GRIS, (hud_x + 340, hud_y + 62, 130, 14), 1)
        pygame.draw.rect(self.pantalla, MORADO, (hud_x + 342, hud_y + 64, int((miedo / 100) * 126), 10))

        color_suma = VERDE if suma >= 100 else CIAN
        lbl_suma = self.pequeno.render(f"Persuasión Total: {suma}/100", True, color_suma)
        self.pantalla.blit(lbl_suma, (hud_x + hud_w - 195, hud_y + 62))

    def dibujar(self):
        self.pantalla.blit(self.fondo, (0, 0))
        fase = getattr(self.partida, "dialogo_fase", "selector")

        if fase in ["chat", "conclusion"]:
            self.dibujar_hud_emocional()

        caja_x = 60
        caja_y = ALTO - 240
        caja_ancho = ANCHO - 120
        caja_alto = 195

        superficie_caja = pygame.Surface((caja_ancho, caja_alto))
        superficie_caja.set_alpha(225)
        superficie_caja.fill(NEGRO)
        self.pantalla.blit(superficie_caja, (caja_x, caja_y))
        pygame.draw.rect(self.pantalla, AZUL, (caja_x, caja_y, caja_ancho, caja_alto), 3)

        if fase == "selector":
            t1 = self.titulo.render("SELECCIONA TU ADVERSARIO", True, BLANCO)
            op1 = self.texto.render("[1] Centinela Alfa - Analítico y desconfiado", True, VERDE)
            op2 = self.texto.render("[2] Espectro Mental - Arrogante pero temeroso", True, MORADO)

            self.pantalla.blit(t1, (caja_x + 30, caja_y + 25))
            self.pantalla.blit(op1, (caja_x + 30, caja_y + 85))
            self.pantalla.blit(op2, (caja_x + 30, caja_y + 130))

        elif fase == "instrucciones":
            titulo_obj = self.titulo.render("OBJETIVO DE NEGOCIACIÓN", True, AMARILLO)
            self.pantalla.blit(titulo_obj, (caja_x + 30, caja_y + 20))

            mensaje_obj = (
                f"Has elegido enfrentar a {self.partida.dialogo_enemigo}. "
                "Conversa con él e intenta convencerlo de no luchar (alcanzando 100 pts de "
                "Confianza + Miedo en 4 turnos). Si no lo logras, comenzará el combate."
            )
            self.dibujar_texto_multilinea(mensaje_obj, caja_x + 30, caja_y + 65, caja_ancho - 60, BLANCO)

            aviso = self.pequeno.render("Presiona [ESPACIO] para iniciar la conversación >>", True, VERDE)
            self.pantalla.blit(aviso, (caja_x + caja_ancho - 365, caja_y + caja_alto - 30))

        elif fase == "chat":
            if self.partida.dialogo_pensando:
                self.partida.dialogo_tiempo_pensando -= 1
                puntos = "." * ((pygame.time.get_ticks() // 300) % 4)
                msg_hilo = self.texto.render(f"[Hilo IA - Qwen2.5] Analizando contexto y emociones{puntos}", True, CIAN)
                self.pantalla.blit(msg_hilo, (caja_x + 25, caja_y + 70))

                if self.partida.dialogo_tiempo_pensando <= 0:
                    from controlador.dialogo_controller import DialogoController
                    temp_ctrl = DialogoController.__new__(DialogoController)
                    temp_ctrl.partida = self.partida
                    temp_ctrl.procesar_respuesta_simulada()
                return

            texto_completo = self.partida.dialogo_texto_ia
            if self.partida.dialogo_letras < len(texto_completo):
                self.partida.dialogo_letras += 0.8

            texto_visible = texto_completo[:int(self.partida.dialogo_letras)]
            self.dibujar_texto_multilinea(texto_visible, caja_x + 25, caja_y + 25, caja_ancho - 50, BLANCO)

            aviso_texto = "[ENTER] Enviar  |  [TAB] Ir directo a pelea"
            aviso = self.pequeno.render(aviso_texto, True, GRIS)
            ancho_aviso = self.pequeno.size(aviso_texto)[0]
            self.pantalla.blit(aviso, (caja_x + caja_ancho - ancho_aviso - 20, caja_y + caja_alto - 72))

            input_y = caja_y + caja_alto - 48
            pygame.draw.rect(self.pantalla, (30, 30, 45), (caja_x + 25, input_y, caja_ancho - 50, 34))
            pygame.draw.rect(self.pantalla, AMARILLO, (caja_x + 25, input_y, caja_ancho - 50, 34), 2)

            cursor = "|" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""
            texto_usuario = self.texto.render(f"Tú > {self.partida.dialogo_input}{cursor}", True, AMARILLO)
            self.pantalla.blit(texto_usuario, (caja_x + 35, input_y + 6))

        elif fase == "conclusion":
            color_res = VERDE if self.partida.dialogo_resultado == "victoria" else ROJO
            self.dibujar_texto_multilinea(self.partida.dialogo_texto_ia, caja_x + 25, caja_y + 35, caja_ancho - 50, color_res)

            aviso = self.pequeno.render("Presiona [ESPACIO] para continuar >>", True, BLANCO)
            self.pantalla.blit(aviso, (caja_x + caja_ancho - 310, caja_y + caja_alto - 35))

        elif fase == "cargando":
            es_victoria = (self.partida.dialogo_resultado == "victoria")
            titulo_str = "REGISTRANDO VICTORIA PACÍFICA..." if es_victoria else "INICIANDO ARENA DE COMBATE..."
            titulo_carga = self.titulo.render(titulo_str, True, BLANCO)
            self.pantalla.blit(titulo_carga, (caja_x + 30, caja_y + 35))

            self.partida.dialogo_carga += 1.5
            barra_x = caja_x + 30
            barra_y = caja_y + 105
            barra_ancho = caja_ancho - 60
            barra_alto = 32

            pygame.draw.rect(self.pantalla, GRIS, (barra_x, barra_y, barra_ancho, barra_alto), 2)
            progreso_tope = min(self.partida.dialogo_carga, 100)
            relleno = int((progreso_tope / 100) * (barra_ancho - 6))
            pygame.draw.rect(self.pantalla, VERDE, (barra_x + 3, barra_y + 3, relleno, barra_alto - 6))

            porcentaje = self.pequeno.render(f"{int(progreso_tope)}%", True, BLANCO)
            self.pantalla.blit(porcentaje, (barra_x + barra_ancho // 2 - 15, barra_y + 7))

            if self.partida.dialogo_carga >= 100:
                self.partida.dialogo_fase = "selector"
                self.partida.dialogo_carga = 0
                self.partida.estado = "principal" if es_victoria else "combate"