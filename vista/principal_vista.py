import pygame
from recursos.constantes import ANCHO, ALTO, NEGRO


class PrincipalVista:

    def __init__(self, pantalla, partida, recursos):

        self.pantalla = pantalla
        self.partida = partida
        self.recursos = recursos

        self.frames = recursos.animaciones["idle_mascota"]
        self.frame = 0
        self.contador = 0

        # Centra horizontalmente y apoya al personaje sobre el suelo/alfombra
        bounding = self.frames[0].get_bounding_rect()
        offset_x = bounding.centerx - self.frames[0].get_width() // 2
        offset_y = bounding.centery - self.frames[0].get_height() // 2
        self.mascota_rect = self.frames[0].get_rect(
            center=(ANCHO // 2 - offset_x, int(ALTO * 0.66) - offset_y)
        )
        self.cuerpo_mascota_rect = bounding.move(self.mascota_rect.topleft)

        self.fuente_boton = pygame.font.Font(None, 26)
        self.fuente_dinero = pygame.font.Font(None, 26)
        self.fuente_modal = pygame.font.Font(None, 34)
        self.fuente_modal_item = pygame.font.Font(None, 23)
        self.fuente_modal_detalle = pygame.font.Font(None, 20)
        self.modal = None
        self.mensaje_modal = ""
        self.mensaje_accion = ""
        self.mensaje_accion_tiempo = 0
        self.rect_modal = pygame.Rect(35, 90, ANCHO - 70, 420)
        self.btn_cerrar_modal = pygame.Rect(
            self.rect_modal.right - 52, self.rect_modal.y + 12, 38, 38
        )
        self.rectangulos_tienda = self._crear_rectangulos_tienda()
        self.btn_crear_pay = pygame.Rect(
            self.rect_modal.right - 165, self.rect_modal.y + 190, 125, 44
        )

        margen_x = max(12, int(ANCHO * 0.025))
        margen_y = max(12, int(ALTO * 0.025))
        ancho_btn_superior = int(ANCHO * 0.12)
        alto_btn_superior = max(34, int(ALTO * 0.057))
        separacion_superior = max(8, int(ANCHO * 0.01))
        self.btn_salir = pygame.Rect(
            ANCHO - ancho_btn_superior - margen_x,
            margen_y,
            ancho_btn_superior,
            alto_btn_superior,
        )
        self.btn_menu = pygame.Rect(
            self.btn_salir.x - ancho_btn_superior - separacion_superior,
            margen_y,
            ancho_btn_superior,
            alto_btn_superior,
        )

        self.btn_habitaciones = self._crear_botones_habitacion(margen_x, margen_y)
        self._botones_accion = self._crear_botones_accion(margen_x)
        self.posiciones_originales_herramientas = {
            "jabon": (24, 320),
            "ducha": (24, 414),
        }
        self.rectangulos_herramientas = {
            nombre: pygame.Rect(posicion, (76, 76))
            for nombre, posicion in self.posiciones_originales_herramientas.items()
        }
        self.herramienta_arrastrada = None
        self.ducha_activa = False
        self.fundido_negro_activo = False
        self.fundido_negro_tiempo = 0

    def iniciar_fundido_negro(self):
        self.fundido_negro_activo = True
        self.fundido_negro_tiempo = 0

    def actualizar_fundido_negro(self):
        if not self.fundido_negro_activo:
            return

        self.fundido_negro_tiempo += 1
        if self.fundido_negro_tiempo >= 150:
            self.fundido_negro_activo = False
            self.fundido_negro_tiempo = 0

    def dibujar_fundido_negro(self):
        if not self.fundido_negro_activo:
            return

        tiempo = self.fundido_negro_tiempo
        if tiempo < 60:
            alpha = round(255 * tiempo / 60)
        elif tiempo < 90:
            alpha = 255
        else:
            alpha = round(255 * (150 - tiempo) / 60)

        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((0, 0, 0, max(0, min(255, alpha))))
        self.pantalla.blit(velo, (0, 0))

    def _crear_rectangulos_tienda(self):
        ancho_tarjeta = 165
        separacion = 10
        x_inicial = self.rect_modal.x + 20
        y = self.rect_modal.y + 65
        return {
            item: {
                "tarjeta": pygame.Rect(
                    x_inicial + indice * (ancho_tarjeta + separacion),
                    y,
                    ancho_tarjeta,
                    220,
                ),
                "imagen": pygame.Rect(
                    x_inicial + indice * (ancho_tarjeta + separacion) + 10,
                    y + 15,
                    68,
                    68,
                ),
                "boton": pygame.Rect(
                    x_inicial + indice * (ancho_tarjeta + separacion) + 12,
                    y + 112,
                    ancho_tarjeta - 24,
                    42,
                ),
            }
            for indice, item in enumerate(self.partida.PRECIOS_TIENDA)
        }

    def _crear_botones_habitacion(self, margen_x, margen_y):
        nombres = (
            ("sala", "Sala"),
            ("habitacion", "Habitación"),
            ("cocina", "Cocina"),
            ("bano", "Baño"),
        )
        alto = max(42, int(ALTO * 0.075))
        separacion = max(6, int(ANCHO * 0.012))
        y = ALTO - margen_y - alto
        ancho = (ANCHO - 2 * margen_x - 3 * separacion) // 4
        return {
            habitacion: pygame.Rect(
                margen_x + indice * (ancho + separacion),
                y,
                ancho,
                alto,
            )
            for indice, (habitacion, _) in enumerate(nombres)
        }

    def _crear_botones_accion(self, margen_x):
        acciones = {
            "habitacion": ("Descansar",),
            "sala": ("Comprar", "Combatir"),
            "cocina": ("Comer", "Cocinar"),
            "bano": (),
        }
        botones = {}
        ancho = int(ANCHO * 0.2)
        alto = max(40, int(ALTO * 0.07))
        separacion = max(8, int(ALTO * 0.018))
        y_inicial = int(ALTO * 0.34)

        for habitacion, nombres in acciones.items():
            botones[habitacion] = {
                nombre: pygame.Rect(
                    margen_x,
                    y_inicial + indice * (alto + separacion),
                    ancho,
                    alto,
                )
                for indice, nombre in enumerate(nombres)
            }
        return botones

    @property
    def btn_acciones(self):
        return self._botones_accion[self.partida.habitacion]

    def _dibujar_boton(self, rect, texto, hover=False, activo=False):
        if activo:
            color_fondo = (70, 105, 155)
        elif hover:
            color_fondo = (65, 65, 75)
        else:
            color_fondo = (35, 35, 40)
        pygame.draw.rect(self.pantalla, color_fondo, rect, border_radius=6)
        pygame.draw.rect(self.pantalla, NEGRO, rect, 2, border_radius=6)

        surf_txt = self.fuente_boton.render(texto, True, (255, 255, 255))
        rect_txt = surf_txt.get_rect(center=rect.center)
        self.pantalla.blit(surf_txt, rect_txt)

    def iniciar_arrastre(self, posicion):
        if self.partida.habitacion != "bano" or self.modal:
            return None
        for nombre, rect in self.rectangulos_herramientas.items():
            if rect.collidepoint(posicion):
                self.herramienta_arrastrada = nombre
                self.mover_herramienta(nombre, posicion)
                return nombre
        return None

    def mover_herramienta(self, nombre, posicion):
        rect = self.rectangulos_herramientas[nombre]
        rect.center = posicion
        if nombre == "ducha":
            self.ducha_activa = rect.colliderect(self.cuerpo_mascota_rect)

    def soltar_herramienta(self, nombre):
        self.rectangulos_herramientas[nombre].topleft = (
            self.posiciones_originales_herramientas[nombre]
        )
        if nombre == "ducha":
            self.ducha_activa = False
        self.herramienta_arrastrada = None

    def restablecer_herramientas(self):
        for nombre, posicion in self.posiciones_originales_herramientas.items():
            self.rectangulos_herramientas[nombre].topleft = posicion
        self.herramienta_arrastrada = None
        self.ducha_activa = False

    def abrir_modal(self, tipo):
        self.modal = tipo
        self.mensaje_modal = ""

    def cerrar_modal(self):
        self.modal = None
        self.mensaje_modal = ""

    def mostrar_mensaje(self, mensaje, duracion=180):
        self.mensaje_accion = mensaje
        self.mensaje_accion_tiempo = duracion

    def rectangulos_comida(self):
        disponibles = (
            item
            for item, cantidad in self.partida.inventario.items()
            if cantidad > 0 and item in self.partida.ITEMS_CONSUMIBLES
        )
        return {
            item: pygame.Rect(
                self.rect_modal.x + 485,
                self.rect_modal.y + 65 + indice * 58,
                110,
                40,
            )
            for indice, item in enumerate(disponibles)
        }

    def accion_modal_en(self, posicion):
        if self.btn_cerrar_modal.collidepoint(posicion):
            return "cerrar", None

        if self.modal == "tienda":
            for item, rects in self.rectangulos_tienda.items():
                if rects["boton"].collidepoint(posicion):
                    return "comprar", item
        elif self.modal == "recetas" and self.btn_crear_pay.collidepoint(posicion):
            return "crear_pay", None
        elif self.modal == "comida":
            for item, rect in self.rectangulos_comida().items():
                if rect.collidepoint(posicion):
                    return "comer", item
        return None

    def manchas_tocadas_por_jabon(self, posiciones):
        rect_jabon = self.rectangulos_herramientas["jabon"]
        return [
            posicion
            for posicion in posiciones
            if rect_jabon.colliderect(self._rect_manchas(posicion))
        ]

    def ducha_sobre_mascota(self):
        return self.rectangulos_herramientas["ducha"].colliderect(
            self.cuerpo_mascota_rect
        )

    def _rect_manchas(self, posicion):
        centro = (
            self.mascota_rect.x + int(posicion[0] * self.mascota_rect.width),
            self.mascota_rect.y + int(posicion[1] * self.mascota_rect.height),
        )
        return pygame.Rect(0, 0, 56, 56).move(
            centro[0] - 28,
            centro[1] - 28,
        )

    def _dibujar_herramienta(self, nombre):
        if nombre == "ducha" and self.ducha_activa:
            imagen = self.recursos.items["ducha_1"]
        else:
            imagen = self.recursos.items[nombre if nombre != "ducha" else "ducha_0"]

        rect = self.rectangulos_herramientas[nombre]
        if imagen is not None:
            self.pantalla.blit(imagen, rect)
        else:
            color = (100, 170, 210) if nombre == "ducha" else (235, 220, 160)
            pygame.draw.rect(self.pantalla, color, rect, border_radius=12)
            etiqueta = "D" if nombre == "ducha" else "J"
            texto = self.fuente_boton.render(etiqueta, True, (40, 40, 40))
            self.pantalla.blit(texto, texto.get_rect(center=rect.center))

    def _dibujar_icono(self, item, rect):
        imagen = self.recursos.items.get(item)
        if imagen is not None:
            if imagen.get_size() != rect.size:
                imagen = pygame.transform.smoothscale(imagen, rect.size)
            self.pantalla.blit(imagen, rect.topleft)
        else:
            pygame.draw.rect(self.pantalla, (210, 210, 210), rect, border_radius=8)
            nombre = self.partida.ITEMS[item]
            texto = self.fuente_modal_detalle.render(nombre[:8], True, NEGRO)
            self.pantalla.blit(texto, texto.get_rect(center=rect.center))

    def _dibujar_modal(self):
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 150))
        self.pantalla.blit(velo, (0, 0))
        pygame.draw.rect(
            self.pantalla, (245, 242, 230), self.rect_modal, border_radius=12
        )
        pygame.draw.rect(
            self.pantalla, NEGRO, self.rect_modal, 2, border_radius=12
        )
        titulos = {
            "tienda": "Tienda",
            "recetas": "Recetas",
            "comida": "Comida disponible",
        }
        titulo = self.fuente_modal.render(titulos[self.modal], True, NEGRO)
        self.pantalla.blit(titulo, (self.rect_modal.x + 22, self.rect_modal.y + 15))
        self._dibujar_boton(self.btn_cerrar_modal, "X")

        if self.modal == "tienda":
            self._dibujar_tienda()
        elif self.modal == "recetas":
            self._dibujar_recetas()
        elif self.modal == "comida":
            self._dibujar_comida()

        if self.mensaje_modal:
            color = (160, 35, 35)
            mensaje = self.fuente_modal_item.render(
                self.mensaje_modal, True, color
            )
            self.pantalla.blit(
                mensaje,
                mensaje.get_rect(
                    center=(
                        self.rect_modal.centerx,
                        self.rect_modal.bottom - 34,
                    )
                ),
            )

    def _dibujar_mensaje_accion(self):
        if not self.mensaje_accion or self.mensaje_accion_tiempo <= 0:
            return

        texto = self.fuente_modal_item.render(
            self.mensaje_accion,
            True,
            (255, 255, 255),
        )
        panel = pygame.Rect(0, 0, texto.get_width() + 32, 46)
        panel.center = (ANCHO // 2, 135)
        velo = pygame.Surface(panel.size, pygame.SRCALPHA)
        velo.fill((35, 35, 40, 225))
        self.pantalla.blit(velo, panel)
        pygame.draw.rect(self.pantalla, (220, 220, 220), panel, 2, border_radius=6)
        self.pantalla.blit(texto, texto.get_rect(center=panel.center))

    def _dibujar_tienda(self):
        for item, rects in self.rectangulos_tienda.items():
            tarjeta = rects["tarjeta"]
            pygame.draw.rect(
                self.pantalla, (255, 255, 255), tarjeta, border_radius=8
            )
            pygame.draw.rect(self.pantalla, NEGRO, tarjeta, 1, border_radius=8)
            self._dibujar_icono(item, rects["imagen"])

            precio = self.partida.PRECIOS_TIENDA[item]
            cantidad = self.partida.inventario[item]
            nombre = self.fuente_modal_detalle.render(
                self.partida.ITEMS[item], True, NEGRO
            )
            nombre_precio = self.fuente_modal_detalle.render(
                f"Precio: {precio}", True, NEGRO
            )
            nombre_cantidad = self.fuente_modal_detalle.render(
                f"Cantidad: {cantidad}", True, NEGRO
            )
            self.pantalla.blit(
                nombre, (rects["imagen"].right + 5, tarjeta.y + 17)
            )
            self.pantalla.blit(
                nombre_precio, (rects["imagen"].right + 5, tarjeta.y + 39)
            )
            self.pantalla.blit(
                nombre_cantidad, (rects["imagen"].right + 5, tarjeta.y + 61)
            )
            self._dibujar_boton(
                rects["boton"],
                "comprar",
                rects["boton"].collidepoint(pygame.mouse.get_pos()),
            )

    def _dibujar_recetas(self):
        imagen_rect = pygame.Rect(
            self.rect_modal.x + 55, self.rect_modal.y + 120, 110, 110
        )
        self._dibujar_icono("pay_manzana", imagen_rect)
        nombre = self.fuente_modal_item.render("Pay de manzana", True, NEGRO)
        ingredientes = self.fuente_modal_detalle.render(
            "Requiere: 1 huevo, 1 leche, 1 manzana y 1 harina",
            True,
            NEGRO,
        )
        self.pantalla.blit(nombre, (self.rect_modal.x + 190, self.rect_modal.y + 135))
        self.pantalla.blit(
            ingredientes, (self.rect_modal.x + 190, self.rect_modal.y + 175)
        )
        self._dibujar_boton(
            self.btn_crear_pay,
            "crear",
            self.btn_crear_pay.collidepoint(pygame.mouse.get_pos()),
        )

    def _dibujar_comida(self):
        botones = self.rectangulos_comida()
        if not botones:
            mensaje = self.fuente_modal_item.render(
                "No hay comida en el inventario.", True, NEGRO
            )
            self.pantalla.blit(
                mensaje,
                mensaje.get_rect(center=(self.rect_modal.centerx, self.rect_modal.centery)),
            )
            return

        for indice, (item, boton) in enumerate(botones.items()):
            fila_y = self.rect_modal.y + 65 + indice * 58
            imagen_rect = pygame.Rect(self.rect_modal.x + 100, fila_y - 4, 48, 48)
            self._dibujar_icono(item, imagen_rect)
            cantidad = self.fuente_modal_item.render(
                f"{self.partida.ITEMS[item]}  x{self.partida.inventario[item]}",
                True,
                NEGRO,
            )
            self.pantalla.blit(cantidad, (self.rect_modal.x + 175, fila_y + 9))
            self._dibujar_boton(
                boton, "comer", boton.collidepoint(pygame.mouse.get_pos())
            )

    def dibujar(self):

        fondo = self.recursos.fondos_principal[self.partida.habitacion]
        self.pantalla.blit(fondo, (0, 0))
        self.pantalla.blit(self.frames[self.frame], self.mascota_rect)

        mascota = self.partida.mascota
        imagen_suciedad = self.recursos.items["suciedad"]
        if imagen_suciedad is not None:
            for posicion in mascota.manchas:
                self.pantalla.blit(imagen_suciedad, self._rect_manchas(posicion))

        imagen_burbujas = self.recursos.items["burbujas"]
        if imagen_burbujas is not None:
            for posicion in mascota.burbujas:
                self.pantalla.blit(imagen_burbujas, self._rect_manchas(posicion))

        if self.partida.habitacion == "bano":
            for nombre in self.rectangulos_herramientas:
                self._dibujar_herramienta(nombre)
        elif self.herramienta_arrastrada:
            self.restablecer_herramientas()

        pos_mouse = pygame.mouse.get_pos()
        texto_dinero = self.fuente_dinero.render(
            f"Dinero: {self.partida.dinero}", True, (255, 255, 255)
        )
        fondo_dinero = pygame.Rect(12, 12, texto_dinero.get_width() + 18, 38)
        pygame.draw.rect(
            self.pantalla, (35, 35, 40), fondo_dinero, border_radius=6
        )
        self.pantalla.blit(
            texto_dinero,
            texto_dinero.get_rect(center=fondo_dinero.center),
        )
        texto_vida = self.fuente_dinero.render(
            f"Vida: {self.partida.vida}%", True, (255, 255, 255)
        )
        fondo_vida = pygame.Rect(
            fondo_dinero.right + 8,
            fondo_dinero.y,
            texto_vida.get_width() + 18,
            fondo_dinero.height,
        )
        pygame.draw.rect(
            self.pantalla, (35, 35, 40), fondo_vida, border_radius=6
        )
        self.pantalla.blit(
            texto_vida,
            texto_vida.get_rect(center=fondo_vida.center),
        )
        self._dibujar_boton(self.btn_menu, "MENÚ", self.btn_menu.collidepoint(pos_mouse))
        self._dibujar_boton(self.btn_salir, "SALIR", self.btn_salir.collidepoint(pos_mouse))
        nombres_habitacion = {
            "sala": "Sala",
            "habitacion": "Habitación",
            "cocina": "Cocina",
            "bano": "Baño",
        }
        for habitacion, boton in self.btn_habitaciones.items():
            self._dibujar_boton(
                boton,
                nombres_habitacion[habitacion],
                boton.collidepoint(pos_mouse),
                habitacion == self.partida.habitacion,
            )

        for nombre, boton in self.btn_acciones.items():
            self._dibujar_boton(boton, nombre, boton.collidepoint(pos_mouse))

        if self.modal:
            self._dibujar_modal()

        self._dibujar_mensaje_accion()
        self.dibujar_fundido_negro()

    def actualizar(self):

        self.contador += 1

        if self.contador >= 6:

            self.contador = 0

            self.frame += 1

            if self.frame >= len(self.frames):

                self.frame = 0

        self.actualizar_fundido_negro()
        if self.mensaje_accion_tiempo > 0:
            self.mensaje_accion_tiempo -= 1
            if self.mensaje_accion_tiempo == 0:
                self.mensaje_accion = ""