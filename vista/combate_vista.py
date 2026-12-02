import pygame

from recursos.constantes import (
    ANCHO,
    ALTO,
    COMBATE_ANIMACION_FRAME_TICKS,
)


class CombateVista:
    def __init__(self, pantalla, partida, recursos):
        self.pantalla = pantalla
        self.partida = partida
        self.fondo_combate = recursos.fondo_combate
        self.recursos = recursos
        self.controlador = None
        self.indices = {"player": 0, "enemy": 0}
        self.contadores = {"player": 0, "enemy": 0}
        self.animacion_anterior = {"player": "", "enemy": ""}
        self.fuente = pygame.font.Font(None, 28)
        self.fuente_grande = pygame.font.Font(None, 52)
        # NUEVO: estado propio de animación de los proyectiles (por id de
        # objeto, ya que ahora varios proyectiles pueden compartir la misma
        # animación "flama_proyectil" pero deben animarse de forma
        # independiente) y una caché de frames ya escalados.
        self._proyectil_frame = {}
        self._cache_escala = {}
        self.escala_luchador = {"player": 0.56, "enemy": 0.72}
        self._cache_luchador = {}
        def ancla_escalada(frames, escala):
            frame = frames[0]
            tamano = (
                max(1, int(frame.get_width() * escala)),
                max(1, int(frame.get_height() * escala)),
            )
            return pygame.transform.scale(frame, tamano).get_bounding_rect()

        self._anclas_luchador = {
            "player": {
                lado: ancla_escalada(
                    recursos.animaciones[f"idle_{lado}_mascota"],
                    self.escala_luchador["player"],
                )
                for lado in ("derecha", "izquierda")
            },
            "enemy": ancla_escalada(
                recursos.animaciones["lancer_idle"],
                self.escala_luchador["enemy"],
            ),
        }

    def obtener_animacion(self, fighter, clave):
        if clave == "enemy":
            if fighter.state in ("jab", "strong", "special"):
                return "lancer_attack"
            if fighter.state == "block":
                return "lancer_defence"
            if fighter.state == "run":
                return "lancer_run"
            return "lancer_idle"

        lado = "derecha" if fighter.facing > 0 else "izquierda"
        if fighter.state in ("jab", "strong", "special"):
            return f"ataque_{lado}_mascota"
        if fighter.state == "block":
            return f"bloqueo_{lado}_mascota"
        if fighter.state == "run":
            return f"run_{lado}_mascota"
        if fighter.state in ("jump", "tumble"):
            return f"salto_{lado}_mascota"
        return f"idle_{lado}_mascota"

    def dibujar_fighter(self, fighter, clave):
        animacion = self.obtener_animacion(fighter, clave)
        if animacion != self.animacion_anterior[clave]:
            self.animacion_anterior[clave] = animacion
            self.indices[clave] = 0
            self.contadores[clave] = 0
        self.contadores[clave] += 1
        frames = self.recursos.animaciones[animacion]
        if self.contadores[clave] >= COMBATE_ANIMACION_FRAME_TICKS:
            self.contadores[clave] = 0
            siguiente = self.indices[clave] + 1
            if animacion.startswith("ataque_") or animacion.endswith("_attack"):
                self.indices[clave] = min(siguiente, len(frames) - 1)
            else:
                self.indices[clave] = siguiente % len(frames)
        sprite = frames[self.indices[clave]]
        mirar_izquierda = clave == "enemy" and fighter.facing < 0
        escala = self.escala_luchador[clave]
        clave_frame = (animacion, self.indices[clave], mirar_izquierda, escala)
        sprite_pequeno = self._cache_luchador.get(clave_frame)
        if sprite_pequeno is None:
            tamano = (
                max(1, int(sprite.get_width() * escala)),
                max(1, int(sprite.get_height() * escala)),
            )
            sprite_pequeno = pygame.transform.scale(sprite, tamano)
            if mirar_izquierda:
                sprite_pequeno = pygame.transform.flip(sprite_pequeno, True, False)
            self._cache_luchador[clave_frame] = sprite_pequeno
        if clave == "player":
            lado = "derecha" if fighter.facing > 0 else "izquierda"
            ancla = self._anclas_luchador["player"][lado]
        else:
            ancla = self._anclas_luchador["enemy"]
        ancla_x = ancla.centerx
        if mirar_izquierda:
            ancla_x = sprite_pequeno.get_width() - ancla_x
        posicion = (
            round(fighter.x + 40 - ancla_x),
            fighter.y - ancla.bottom,
        )
        self.pantalla.blit(sprite_pequeno, posicion)
        rect = sprite_pequeno.get_rect(topleft=posicion)

        if getattr(fighter, "flash_timer", 0) > 0:
            expansion = 4 + (10 - fighter.flash_timer) * 2
            pygame.draw.ellipse(
                self.pantalla,
                (115, 255, 165),
                rect.inflate(expansion, expansion),
                3,
            )

    def _frame_proyectil(self, nombre_animacion, indice, escala, mirar_izquierda):
        clave = (nombre_animacion, indice, escala, mirar_izquierda)
        cacheado = self._cache_escala.get(clave)
        if cacheado is not None:
            return cacheado
        frames = self.recursos.animaciones.get(nombre_animacion)
        if not frames:
            return None
        original = frames[indice % len(frames)]
        if escala != 1.0:
            ancho = max(1, int(original.get_width() * escala))
            alto = max(1, int(original.get_height() * escala))
            # Usar scale() y no smoothscale(): con pixel art, smoothscale
            # difumina los bordes (mismo problema que ya resolviste con
            # BurbujaSprite).
            original = pygame.transform.scale(original, (ancho, alto))
        if mirar_izquierda:
            original = pygame.transform.flip(original, True, False)
        self._cache_escala[clave] = original
        return original

    def dibujar_proyectiles(self):
        vivos = set()
        for proyectil in self.controlador.projectiles:
            pid = id(proyectil)
            vivos.add(pid)
            if proyectil.get("tipo") == "aereo":
                x, y = int(proyectil["x"]), int(proyectil["y"])
                if proyectil.get("warning", 0) > 0:
                    caja = pygame.Rect(x - 18, 82, 36, ALTO - 105)
                    overlay = pygame.Surface(caja.size, pygame.SRCALPHA)
                    progreso = proyectil["warning"] / 38
                    overlay.fill((80, 255, 100, 16 + int(22 * (1 - progreso))))
                    self.pantalla.blit(overlay, caja)
                    pygame.draw.rect(self.pantalla, (100, 255, 120), caja, 2)
                    pygame.draw.rect(
                        self.pantalla,
                        (130, 255, 100),
                        (x - 26, ALTO - 88, 52, 18),
                        2,
                    )
                else:
                    pygame.draw.polygon(
                        self.pantalla,
                        (100, 255, 110),
                        [(x, y - 18), (x + 13, y), (x, y + 18), (x - 13, y)],
                    )
                    pygame.draw.rect(self.pantalla, (220, 255, 170), (x - 4, y - 9, 8, 18))
                continue
            nombre_animacion = proyectil.get("animacion", "flama_proyectil")
            escala = proyectil.get("escala", 0.5)
            contador = self._proyectil_frame.get(pid, 0) + 1
            self._proyectil_frame[pid] = contador
            frames = self.recursos.animaciones.get(nombre_animacion)
            if not frames:
                # Reserva por si todavía no existe la animación cargada.
                pygame.draw.circle(self.pantalla, (255, 210, 70), (int(proyectil["x"]), int(proyectil["y"])), 8)
                continue
            indice = (contador // 4) % len(frames)
            mirar_izquierda = proyectil.get("vx", 0) < 0
            sprite = self._frame_proyectil(nombre_animacion, indice, escala, mirar_izquierda)
            rect = sprite.get_rect(center=(int(proyectil["x"]), int(proyectil["y"])))
            self.pantalla.blit(sprite, rect)

        # Limpieza del contador de animación de proyectiles que ya no existen.
        for pid in list(self._proyectil_frame):
            if pid not in vivos:
                del self._proyectil_frame[pid]

    def dibujar_efectos(self):
        for efecto in self.controlador.efectos:
            progreso = efecto["vida"] / efecto["duracion"]
            x, y = int(efecto["x"]), int(efecto["y"])
            color = efecto["color"]
            if efecto["tipo"] == "aviso_aereo":
                ancho = int(74 * (1 - progreso)) + 18
                pygame.draw.rect(self.pantalla, color, (x - ancho // 2, y - 9, ancho, 18), 2)
                continue

            if efecto["tipo"] == "orbe_empuje":
                radio = int(18 + 72 * (1 - progreso))
                pygame.draw.circle(self.pantalla, color, (x, y), radio, 3)
                pygame.draw.circle(
                    self.pantalla,
                    (215, 245, 255),
                    (x, y),
                    max(4, radio // 5),
                )
                continue

            radio = max(3, int(25 * (1 - progreso)))
            if efecto["tipo"] == "tajo":
                pygame.draw.line(self.pantalla, color, (x - radio, y + radio), (x + radio, y - radio), 5)
                pygame.draw.line(
                    self.pantalla,
                    (225, 255, 210),
                    (x - radio // 2, y + radio),
                    (x + radio, y),
                    2,
                )
            elif efecto["tipo"] == "pulso":
                pygame.draw.rect(self.pantalla, color, (x - radio, y - radio, radio * 2, radio * 2), 3)
                pygame.draw.rect(
                    self.pantalla,
                    (220, 255, 210),
                    (x - radio // 2, y - radio // 2, radio, radio),
                    2,
                )
            else:
                puntos = [
                    (x, y - radio),
                    (x + radio, y),
                    (x, y + radio),
                    (x - radio, y),
                ]
                pygame.draw.polygon(self.pantalla, color, puntos, 3)
                pygame.draw.rect(self.pantalla, (225, 255, 190), (x - 4, y - 4, 8, 8))

    def dibujar_barra(self, x, y, ancho, valor, maximo, color, etiqueta):
        pygame.draw.rect(self.pantalla, (35, 35, 35), (x, y, ancho, 18))
        ancho_actual = int(ancho * max(0, valor) / maximo)
        pygame.draw.rect(self.pantalla, color, (x, y, ancho_actual, 18))
        pygame.draw.rect(self.pantalla, (220, 220, 220), (x, y, ancho, 18), 2)
        texto = self.fuente.render(etiqueta, True, (255, 255, 255))
        self.pantalla.blit(texto, (x, y - 24))

    def dibujar(self):
        self.pantalla.blit(self.fondo_combate, (0, 0))
        if self.controlador is not None:
            self.dibujar_fighter(self.controlador.player, "player")
            self.dibujar_fighter(self.controlador.enemy, "enemy")
            self.dibujar_proyectiles()
            self.dibujar_efectos()

            self.dibujar_barra(40, 70, 280, self.controlador.player.health, 1000, (72, 190, 92), "JUGADOR")
            self.dibujar_barra(480, 70, 280, self.controlador.enemy.health, 1000, (190, 72, 72), "ENTIDAD")

            pygame.draw.rect(self.pantalla, (45, 45, 45), (40, 100, 280, 10))
            ancho_super = int(280 * self.controlador.player.super / 240)
            pygame.draw.rect(self.pantalla, (70, 150, 230), (40, 100, ancho_super, 10))

            if self.controlador.player.health <= 0:
                mensaje = self.fuente_grande.render("DERROTA", True, (255, 90, 90))
                self.pantalla.blit(mensaje, (ANCHO // 2 - mensaje.get_width() // 2, ALTO // 2 - 26))
            elif self.controlador.enemy.health <= 0:
                mensaje = self.fuente_grande.render("VICTORIA", True, (90, 255, 130))
                self.pantalla.blit(mensaje, (ANCHO // 2 - mensaje.get_width() // 2, ALTO // 2 - 26))

            if self.controlador.fin_timer is not None:
                texto_fin = self.fuente.render(
                    "Volviendo al menu principal...",
                    True,
                    (255, 255, 255),
                )
                self.pantalla.blit(
                    texto_fin,
                    (ANCHO // 2 - texto_fin.get_width() // 2, ALTO // 2 + 32),
                )

            if self.controlador.pausado:
                velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
                velo.fill((0, 0, 0, 150))
                self.pantalla.blit(velo, (0, 0))
                titulo = self.fuente_grande.render("PAUSA", True, (255, 255, 255))
                instruccion = self.fuente.render(
                    "ESC / ENTER: continuar    Q: menu principal",
                    True,
                    (220, 240, 225),
                )
                self.pantalla.blit(
                    titulo,
                    (ANCHO // 2 - titulo.get_width() // 2, ALTO // 2 - 45),
                )
                self.pantalla.blit(
                    instruccion,
                    (ANCHO // 2 - instruccion.get_width() // 2, ALTO // 2 + 12),
                )