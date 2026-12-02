import pygame
from recursos.constantes import (
    ANCHO,
    ETIQUETAS_CONTROLES,
    NEGRO,
    ROJO,
)


class InicioVista:
    def __init__(self, pantalla, partida, recursos):
        self.pantalla = pantalla
        self.partida = partida
        self.fondo = recursos.fondo

        self.fuente_titulo = pygame.font.Font(None, 56)
        self.fuente_texto = pygame.font.Font(None, 36)
        self.fuente_boton = pygame.font.Font(None, 34)
        self.fuente_control = pygame.font.Font(None, 22)

        # Estado interno de esta vista: "cargando", "menu", "ajustes"
        self.fase = "cargando"
        self.progreso_carga = 0
        self.inicio_intro_ms = None
        self.volumen = 0.5
        self.sonido_activo = True

        # Rectángulos de botones del menú principal
        ancho_btn, alto_btn = 220, 48
        x_centrado = ANCHO // 2 - ancho_btn // 2
        self.btn_play = pygame.Rect(x_centrado, 220, ancho_btn, alto_btn)
        self.btn_ajustes = pygame.Rect(x_centrado, 285, ancho_btn, alto_btn)
        self.btn_salir = pygame.Rect(x_centrado, 350, ancho_btn, alto_btn)

        # Botones dentro de ajustes
        self.btn_toggle_sonido = pygame.Rect(x_centrado, 240, ancho_btn, alto_btn)
        self.btn_volumen_bajar = pygame.Rect(ANCHO // 2 - 105, 305, 48, 42)
        self.btn_volumen_subir = pygame.Rect(ANCHO // 2 + 57, 305, 48, 42)
        self.btn_controles = pygame.Rect(x_centrado, 370, ancho_btn, alto_btn)
        self.btn_volver = pygame.Rect(x_centrado, 430, ancho_btn, alto_btn)
        self.btn_consultas = pygame.Rect(x_centrado, 490, ancho_btn, alto_btn)
        self.rectangulos_controles = {
            accion: pygame.Rect(520, 145 + indice * 30, 220, 26)
            for indice, accion in enumerate(self.partida.controles)
        }
        self.btn_restablecer_controles = pygame.Rect(255, 535, 170, 42)
        self.btn_volver_controles = pygame.Rect(445, 535, 170, 42)
        self.control_en_espera = None
        self.mensaje_controles = ""

    def saltar_intro(self):
        if self.fase == "cargando":
            self.progreso_carga = 100
            self.fase = "menu"

    def _dibujar_boton(self, rect, texto, hover=False):
        color_fondo = (170, 45, 45) if hover else (40, 40, 40)
        color_borde = NEGRO
        pygame.draw.rect(self.pantalla, color_fondo, rect, border_radius=8)
        pygame.draw.rect(self.pantalla, color_borde, rect, 2, border_radius=8)

        surf_txt = self.fuente_boton.render(texto, True, (255, 255, 255))
        rect_txt = surf_txt.get_rect(center=rect.center)
        self.pantalla.blit(surf_txt, rect_txt)

    def dibujar(self):
        self.pantalla.blit(self.fondo, (0, 0))
        pos_mouse = pygame.mouse.get_pos()

        if self.fase == "cargando":
            if self.inicio_intro_ms is None:
                self.inicio_intro_ms = pygame.time.get_ticks()
            transcurrido = pygame.time.get_ticks() - self.inicio_intro_ms
            self.progreso_carga = min(100, int(transcurrido / 600))

            titulo = self.fuente_titulo.render("LUDUS MENTIS", True, NEGRO)
            self.pantalla.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 140))

            txt_carga = self.fuente_texto.render(f"Cargando... {self.progreso_carga}%", True, NEGRO)
            self.pantalla.blit(txt_carga, (ANCHO // 2 - txt_carga.get_width() // 2, 220))

            barra_ancho = min(360, ANCHO - 80)
            barra_alto = 26
            barra_x = ANCHO // 2 - barra_ancho // 2
            barra_y = 270

            pygame.draw.rect(self.pantalla, NEGRO, (barra_x, barra_y, barra_ancho, barra_alto), 2)
            relleno_ancho = int((barra_ancho - 4) * (self.progreso_carga / 100))
            if relleno_ancho > 0:
                pygame.draw.rect(self.pantalla, ROJO, (barra_x + 2, barra_y + 2, relleno_ancho, barra_alto - 4))

            if transcurrido >= 60_000:
                self.progreso_carga = 100
                self.fase = "menu"

        elif self.fase == "menu":
            titulo = self.fuente_titulo.render("LUDUS MENTIS", True, NEGRO)
            self.pantalla.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 120))

            self._dibujar_boton(self.btn_play, "PLAY", self.btn_play.collidepoint(pos_mouse))
            self._dibujar_boton(self.btn_ajustes, "AJUSTES", self.btn_ajustes.collidepoint(pos_mouse))
            self._dibujar_boton(self.btn_salir, "SALIR", self.btn_salir.collidepoint(pos_mouse))

        elif self.fase == "ajustes":
            titulo = self.fuente_titulo.render("AJUSTES", True, NEGRO)
            self.pantalla.blit(titulo, (ANCHO // 2 - titulo.get_width() // 2, 120))

            estado_sonido = "SONIDO: ON" if self.sonido_activo else "SONIDO: OFF"
            self._dibujar_boton(self.btn_toggle_sonido, estado_sonido, self.btn_toggle_sonido.collidepoint(pos_mouse))
            etiqueta_volumen = self.fuente_texto.render(
                f"{round(self.volumen * 100)}%", True, NEGRO
            )
            rect_volumen = etiqueta_volumen.get_rect(
                center=(ANCHO // 2, self.btn_volumen_bajar.centery)
            )
            self.pantalla.blit(etiqueta_volumen, rect_volumen)
            self._dibujar_boton(
                self.btn_volumen_bajar,
                "-",
                self.btn_volumen_bajar.collidepoint(pos_mouse),
            )
            self._dibujar_boton(
                self.btn_volumen_subir,
                "+",
                self.btn_volumen_subir.collidepoint(pos_mouse),
            )
            self._dibujar_boton(            self.btn_controles,
            "CAMBIAR TECLAS",
            self.btn_controles.collidepoint(pos_mouse),
            )
            self._dibujar_boton(
            self.btn_volver, "VOLVER", self.btn_volver.collidepoint(pos_mouse))
            self._dibujar_boton(
                self.btn_consultas,
                "CONSULTAS SQLITE",
                self.btn_consultas.collidepoint(pos_mouse),
            )
        elif self.fase == "controles":
            titulo = self.fuente_titulo.render("CONTROLES", True, NEGRO)
            self.pantalla.blit(
                titulo,
                (ANCHO // 2 - titulo.get_width() // 2, 55),
            )
            instrucciones = self.fuente_control.render(
                "Selecciona una acción y presiona la tecla nueva.",
                True,
                NEGRO,
            )
            self.pantalla.blit(
                instrucciones,
                instrucciones.get_rect(center=(ANCHO // 2, 112)),
            )
            for accion, rect in self.rectangulos_controles.items():
                etiqueta = self.fuente_control.render(
                    ETIQUETAS_CONTROLES[accion],
                    True,
                    NEGRO,
                )
                self.pantalla.blit(etiqueta, (60, rect.y + 4))
                esperando = self.control_en_espera == accion
                texto = (
                    "PRESIONA UNA TECLA"
                    if esperando
                    else pygame.key.name(self.partida.controles[accion]).upper()
                )
                self._dibujar_boton(
                    rect,
                    texto,
                    rect.collidepoint(pos_mouse) or esperando,
                )
            self._dibujar_boton(
                self.btn_restablecer_controles,
                "RESTAURAR",
                self.btn_restablecer_controles.collidepoint(pos_mouse),
            )
            self._dibujar_boton(
                self.btn_volver_controles,
                "VOLVER",
                self.btn_volver_controles.collidepoint(pos_mouse),
            )
            if self.mensaje_controles:
                aviso = self.fuente_control.render(
                    self.mensaje_controles,
                    True,
                    (150, 35, 35),
                )
                self.pantalla.blit(
                    aviso,
                    aviso.get_rect(center=(ANCHO // 2, 515)),
                )
