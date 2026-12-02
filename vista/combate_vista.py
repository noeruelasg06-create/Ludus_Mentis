import pygame

from recursos.constantes import (
    ANCHO,
    ALTO,
    COMBATE_ANIMACION_FRAME_TICKS,
    COMBATE_SUELO,
)


class CombateVista:
    SPECTRO_ATAQUE_Y = 314
    SPECTRO_ATAQUE_ALTO = 152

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
        self.escala_enemigos = {
            "centinela_alfa": 0.72,
            "espectro_mental": 0.62,
        }
        self._cache_luchador = {}
        self.animaciones_efecto = {
            "aviso_aereo": "aviso_aereo",
            "orbe_empuje": "orbe_empuje",
            "pulso": "pulso",
            "impacto": "pulso",
            "tajo": "tajo",
        }
        self.escala_efecto = {
            "aviso_aereo": 0.48,
            "orbe_empuje": 0.58,
            "pulso": 0.52,
            "impacto": 0.52,
            "tajo": 0.43,
        }
        def ancla_escalada(frames, escala):
            frame = frames[0]
            tamano = (
                max(1, int(frame.get_width() * escala)),
                max(1, int(frame.get_height() * escala)),
            )
            frame_escalado = pygame.transform.scale(frame, tamano)
            mascara = pygame.mask.from_surface(frame_escalado, 64)
            return mascara.to_surface(
                setcolor=(255, 255, 255, 255),
                unsetcolor=(0, 0, 0, 0),
            ).get_bounding_rect()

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
            "spectro": ancla_escalada(
                recursos.animaciones["spectro_idle"],
                self.escala_enemigos["espectro_mental"],
            ),
        }

    def codigo_enemigo(self):
        return getattr(self.partida, "dialogo_personaje_id", "") or "centinela_alfa"

    def nombre_enemigo(self):
        return {
            "centinela_alfa": "Lancer",
            "espectro_mental": "Spectro",
        }.get(
            self.codigo_enemigo(),
            getattr(self.partida, "dialogo_enemigo", "") or "Enemigo",
        )

    def obtener_animacion(self, fighter, clave):
        if clave == "enemy":
            if self.codigo_enemigo() == "espectro_mental":
                if fighter.state == "special":
                    return "spectro_air_attack"
                if fighter.state in ("jab", "strong"):
                    return "spectro_attack"
                if fighter.state == "run":
                    return "spectro_run"
                return "spectro_idle"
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
        animacion_spectro_ataque = (
            clave == "enemy"
            and self.codigo_enemigo() == "espectro_mental"
            and animacion in ("spectro_attack", "spectro_air_attack")
        )
        if animacion_spectro_ataque:
            duracion = self.controlador.duracion_estado(fighter)
            ticks_por_frame = max(
                1,
                (duracion - 1 + len(frames) - 1) // len(frames),
            )
            self.indices[clave] = min(
                max(0, fighter.state_time - 1) // ticks_por_frame,
                len(frames) - 1,
            )
            self.contadores[clave] = 0
        elif self.contadores[clave] >= COMBATE_ANIMACION_FRAME_TICKS:
            self.contadores[clave] = 0
            siguiente = self.indices[clave] + 1
            if animacion.startswith("ataque_") or animacion.endswith("_attack"):
                self.indices[clave] = min(siguiente, len(frames) - 1)
            else:
                self.indices[clave] = siguiente % len(frames)
        sprite = frames[self.indices[clave]]
        codigo_enemigo = self.codigo_enemigo()
        ataque_spectro = (
            clave == "enemy"
            and codigo_enemigo == "espectro_mental"
            and animacion in ("spectro_attack", "spectro_air_attack")
        )
        ataque_lateral_spectro = (
            clave == "enemy"
            and codigo_enemigo == "espectro_mental"
            and animacion == "spectro_attack"
        )
        mirar_izquierda = clave == "enemy" and fighter.facing < 0
        if ataque_spectro and not ataque_lateral_spectro:
            mirar_izquierda = clave == "enemy" and fighter.facing > 0
        escala = (
            self.escala_enemigos.get(codigo_enemigo, self.escala_luchador["enemy"])
            if clave == "enemy"
            else self.escala_luchador[clave]
        )
        recorte_ataque_spectro = animacion_spectro_ataque
        if recorte_ataque_spectro:
            alto_idle = self.recursos.animaciones["spectro_idle"][0].get_bounding_rect(
                min_alpha=64
            ).height
            escala *= alto_idle / self.SPECTRO_ATAQUE_ALTO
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
        if recorte_ataque_spectro:
            inicio_vertical = round(self.SPECTRO_ATAQUE_Y * escala)
            alto_visible = round(self.SPECTRO_ATAQUE_ALTO * escala)
            sprite_pequeno = sprite_pequeno.subsurface(
                (0, inicio_vertical, sprite_pequeno.get_width(), alto_visible)
            ).copy()
        if clave == "player":
            lado = "derecha" if fighter.facing > 0 else "izquierda"
            ancla = self._anclas_luchador["player"][lado]
            ancla_x = ancla.centerx
        else:
            variante = "spectro" if codigo_enemigo == "espectro_mental" else "enemy"
            ancla = self._anclas_luchador[variante]
            if recorte_ataque_spectro:
                limites_ataque = frames[0].get_bounding_rect(min_alpha=64)
                ancla_x = round(limites_ataque.centerx * escala)
            else:
                ancla_x = ancla.centerx
        if mirar_izquierda:
            ancla_x = sprite_pequeno.get_width() - ancla_x
        posicion_y = (
            fighter.y - round(self.SPECTRO_ATAQUE_ALTO * escala)
            if recorte_ataque_spectro
            else fighter.y - ancla.bottom
        )
        posicion = (
            round(fighter.x + 40 - ancla_x),
            posicion_y,
        )
        self.pantalla.blit(sprite_pequeno, posicion)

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

    def _escala_proyectil(self, proyectil, frames):
        if proyectil.get("animacion") != "proyectil_violeta":
            return proyectil.get("escala", 0.5)

        es_jugador = proyectil["owner"] is self.controlador.player
        if es_jugador:
            animacion_idle = "idle_derecha_mascota"
            escala_personaje = self.escala_luchador["player"]
        else:
            codigo = self.codigo_enemigo()
            animacion_idle = (
                "spectro_idle"
                if codigo == "espectro_mental"
                else "lancer_idle"
            )
            escala_personaje = self.escala_enemigos.get(
                codigo,
                self.escala_luchador["enemy"],
            )

        alto_personaje = (
            self.recursos.animaciones[animacion_idle][0]
            .get_bounding_rect(min_alpha=64)
            .height
            * escala_personaje
        )
        dimension_proyectil = max(
            max(
                frame.get_bounding_rect(min_alpha=64).width,
                frame.get_bounding_rect(min_alpha=64).height,
            )
            for frame in frames
        )
        return alto_personaje / dimension_proyectil

    def dibujar_proyectiles(self):
        vivos = set()
        for proyectil in self.controlador.projectiles:
            pid = id(proyectil)
            vivos.add(pid)
            if proyectil.get("delay", 0) > 0:
                continue
            if proyectil.get("tipo") == "aereo":
                x, y = int(proyectil["x"]), int(proyectil["y"])
                if proyectil.get("warning", 0) > 0:
                    frames = self.recursos.animaciones["aviso_aereo"]
                    transcurrido = 38 - proyectil["warning"]
                    indice = min(
                        transcurrido * len(frames) // 38,
                        len(frames) - 1,
                    )
                    sprite = self._frame_proyectil(
                        "aviso_aereo",
                        indice,
                        self.escala_efecto["aviso_aereo"],
                        False,
                    )
                    self.pantalla.blit(
                        sprite,
                        sprite.get_rect(center=(x, COMBATE_SUELO - 12)),
                    )
                else:
                    contador = self._proyectil_frame.get(pid, 0) + 1
                    self._proyectil_frame[pid] = contador
                    frames = self.recursos.animaciones["pulso"]
                    indice = (contador // 4) % len(frames)
                    sprite = self._frame_proyectil(
                        "pulso",
                        indice,
                        0.32,
                        False,
                    )
                    self.pantalla.blit(sprite, sprite.get_rect(center=(x, y)))
                continue
            nombre_animacion = proyectil.get("animacion", "flama_proyectil")
            frames = self.recursos.animaciones.get(nombre_animacion)
            if not frames:
                raise ValueError(
                    f"No existe la animación '{nombre_animacion}' del proyectil."
                )
            escala = self._escala_proyectil(proyectil, frames)
            contador = self._proyectil_frame.get(pid, 0) + 1
            self._proyectil_frame[pid] = contador
            indice = (contador // 4) % len(frames)
            mirar_izquierda = proyectil.get("vx", 0) < 0
            sprite = self._frame_proyectil(nombre_animacion, indice, escala, mirar_izquierda)
            if proyectil.get("vy", 0) > 0 and proyectil.get("vx", 0) == 0:
                sprite = pygame.transform.rotate(sprite, -90)
            rect = sprite.get_rect(center=(int(proyectil["x"]), int(proyectil["y"])))
            self.pantalla.blit(sprite, rect)

        # Limpieza del contador de animación de proyectiles que ya no existen.
        for pid in list(self._proyectil_frame):
            if pid not in vivos:
                del self._proyectil_frame[pid]

    def dibujar_efectos(self):
        for efecto in self.controlador.efectos:
            nombre_animacion = self.animaciones_efecto.get(efecto["tipo"])
            if nombre_animacion is None:
                raise ValueError(f"El efecto '{efecto['tipo']}' no tiene sprite asignado.")
            frames = self.recursos.animaciones[nombre_animacion]
            duracion = max(1, efecto["duracion"])
            transcurrido = duracion - efecto["vida"]
            indice = min(
                transcurrido * len(frames) // duracion,
                len(frames) - 1,
            )
            sprite = self._frame_proyectil(
                nombre_animacion,
                indice,
                self.escala_efecto[efecto["tipo"]],
                False,
            )
            self.pantalla.blit(
                sprite,
                sprite.get_rect(center=(int(efecto["x"]), int(efecto["y"]))),
            )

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
            self.dibujar_barra(
                480,
                70,
                280,
                self.controlador.enemy.health,
                1000,
                (190, 72, 72),
                self.nombre_enemigo().upper(),
            )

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