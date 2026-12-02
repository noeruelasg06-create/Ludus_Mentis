import json
import random
from pathlib import Path

import pygame

from recursos.constantes import (
    ANCHO,
    COMBATE_ANIMACION_ATAQUE_TICKS,
    COMBATE_ANIMACION_BLOQUEO_TICKS,
    COMBATE_SUELO,
    COMBATE_VELOCIDAD,
    COMBATE_RECOMPENSA_VICTORIA,
    CONTROLES_PREDETERMINADOS,
    GRAVEDAD,
    SALTO_ALTURA,
    SALTO_DOBLE_ALTURA,
)


class Fighter:
    def __init__(self, x, y, facing=1):
        self.x = x
        self.y = y
        self.suelo = y
        self.facing = facing
        self.health = 1000
        self.super = 40
        self.stamina = 0
        self.state = "idle"
        self.state_time = 0
        self.vx = 0.0
        self.vy = 0.0
        self.grounded = True
        self.blocking = False
        self.parrying = False
        self.hitstun = 0
        self.hitstop = 0
        self.combo = 0
        self.combo_timer = 0
        self.revive = True
        self.attack_id = None
        self.hit_victims = set()
        # NUEVO: permite que un estado (p. ej. el "lanzamiento" de la
        # entidad) reutilice la animación de ataque SOLO como animación,
        # sin que resolver_combate lo trate también como golpe cuerpo a
        # cuerpo (el daño de ese ataque ya lo da el proyectil).
        self.sin_golpe_cuerpo = False
        self.saltos_usados = 0


class CombateController:
    SPECTRO_DURACION_ATAQUE = 25
    SPECTRO_DURACION_ATAQUE_AEREO = 36
    SPECTRO_RETRASO_PROYECTIL = 17
    SPECTRO_RETRASO_ATAQUE_AEREO = 22
    SPECTRO_ALTURA_PROYECTIL = 41

    DATOS_ESTADOS_BASE = {
        "idle": {"dur": 8},
        "run": {"dur": 8},
        "jump": {"dur": 8},
        "crouch": {"dur": 8},
        "block": {"dur": 8},
        "parry": {"dur": 60},
        "jab": {
            "dur": COMBATE_ANIMACION_ATAQUE_TICKS,
            "damage": 55,
            "strength": "light",
            "hitstun": 12,
            "hitstop": 4,
            "knockback": 4,
        },
        "strong": {
            "dur": COMBATE_ANIMACION_ATAQUE_TICKS,
            "damage": 110,
            "strength": "medium",
            "hitstun": 18,
            "hitstop": 6,
            "knockback": 7,
        },
        "special": {
            "dur": 24,
            "damage": 150,
            "strength": "special",
            "hitstun": 24,
            "hitstop": 8,
            "knockback": 10,
            "bar_use": 40,
        },
        "hitstun": {"dur": 12},
        "tumble": {"dur": 20},
        "defeated": {"dur": 30},
    }

    # Estados en los que el personaje está "comprometido" con una acción:
    # mientras dure, la entrada de movimiento/agache/bloqueo no debe poder
    # interrumpirlo (ver actualizar_movimiento).
    ESTADOS_OCUPADO = ("jab", "strong", "special", "parry", "hitstun", "tumble", "defeated")

    # Ventana (en frames) durante la cual un "parry" realmente para un golpe.
    VENTANA_PARRY = 60

    # NUEVO: configuración de la ENTIDAD por dificultad (reemplaza al viejo
    # IA_PROFILES / actualizar_ia, que hacía que la entidad caminara y
    # peleara cuerpo a cuerpo como un rival normal). Ahora es una entidad
    # que se teletransporta por la arena y lanza proyectiles, con un
    # bloqueo ocasional si te acercas a golpearla.
    ENTIDAD_CONFIG = {
        "easy":      {"cooldown_teleport": 180, "cooldown_ataque": 180, "cooldown_aereo": 420, "proyectiles": 1, "velocidad": 3, "daño_proyectil": 35, "prob_bloqueo": 0.05},
        "normal":    {"cooldown_teleport": 130, "cooldown_ataque": 120, "cooldown_aereo": 300, "proyectiles": 1, "velocidad": 4, "daño_proyectil": 50, "prob_bloqueo": 0.12},
        "hard":      {"cooldown_teleport": 55,  "cooldown_ataque": 42, "cooldown_aereo": 135, "proyectiles": 3, "velocidad": 7, "daño_proyectil": 120, "prob_bloqueo": 0.50},
        "very_hard": {"cooldown_teleport": 40,  "cooldown_ataque": 28, "cooldown_aereo": 105, "proyectiles": 4, "velocidad": 8, "daño_proyectil": 150, "prob_bloqueo": 0.70},
    }

    def __init__(self, partida, recursos=None, persistencia=None):
        self.partida = partida
        if not hasattr(self.partida, "bono_pay_pendiente"):
            self.partida.bono_pay_pendiente = False
        if not hasattr(self.partida, "controles"):
            self.partida.controles = CONTROLES_PREDETERMINADOS.copy()
        self.recursos = recursos
        self.persistencia = persistencia
        ruta = Path(__file__).resolve().parent.parent / "modelo" / "guerrero.json"
        if ruta.is_file():
            with ruta.open("r", encoding="utf-8") as archivo:
                self.datos = json.load(archivo)
        else:
            self.datos = {"states": self.DATOS_ESTADOS_BASE}

        suelo = COMBATE_SUELO
        self.player = Fighter(125, suelo, 1)
        self.player.health = self.partida.vida * 10
        self.enemy = Fighter(595, suelo, -1)
        self.players = (self.player, self.enemy)
        self.difficulty = "normal"
        self.evitar_ataques_aereos = False

        # NUEVO: temporizadores de la entidad (reemplazan ai_timer/ai_action).
        self._reiniciar_temporizadores_entidad()
        self.entidad_timer_bloqueo = 0
        self.evitar_ataques_aereos = False

        self.projectiles = []
        self.efectos = []
        self.bono_pay_activo = False
        self.pausado = False
        self.fin_timer = None
        self.batalla_resuelta = False
        self.pressed = set()
        self.held = set()
        self.attack_sequence = 0
        self.enemy_edge_hits = 0
        self.empuje_timer = 0
        self.empuje_orbe_disparada = False
        self.mascota_pocision_X = self.player.x
        self.mascota_pocision_Y = self.player.y
        self.mascota_movimiento = False
        self.mascota_direccion = "derecha"
        self.mascota_accion = None
        self.mascota_bloqueando = False

    def reproducir_efecto(self, nombre):
        if self.recursos:
            self.recursos.reproducir_efecto(nombre)

    def _tecla(self, accion):
        return self.partida.controles.get(
            accion,
            CONTROLES_PREDETERMINADOS[accion],
        )

    def _reiniciar_temporizadores_entidad(self):
        config = self.ENTIDAD_CONFIG[self.difficulty]
        self.entidad_timer_teleport = config["cooldown_teleport"]
        self.entidad_timer_ataque = config["cooldown_ataque"]
        self.entidad_timer_aereo = config["cooldown_aereo"]

    def agregar_efecto(self, tipo, x, y, color=(90, 255, 120), duracion=18):
        self.efectos.append({
            "tipo": tipo,
            "x": float(x),
            "y": float(y),
            "color": color,
            "vida": duracion,
            "duracion": duracion,
        })

    def reiniciar_pelea(self):
        suelo = COMBATE_SUELO
        self.bono_pay_activo = self.partida.bono_pay_pendiente
        self.partida.bono_pay_pendiente = False
        self.player = Fighter(125, suelo, 1)
        self.player.health = self.partida.vida * 10
        self.enemy = Fighter(595, suelo, -1)
        self.players = (self.player, self.enemy)
        self.projectiles.clear()
        self.efectos.clear()
        self.pausado = False
        self.fin_timer = None
        self.batalla_resuelta = False
        self.pressed.clear()
        self.held.clear()
        self.attack_sequence = 0
        self.enemy_edge_hits = 0
        self.empuje_timer = 0
        self.empuje_orbe_disparada = False
        self._reiniciar_temporizadores_entidad()
        self.entidad_timer_bloqueo = 0
        self.mascota_pocision_X = self.player.x
        self.mascota_pocision_Y = self.player.y
        self.mascota_movimiento = False
        self.mascota_direccion = "derecha"
        self.mascota_accion = None
        self.mascota_bloqueando = False

    def procesar_eventos(self, eventos):
        self.pressed.clear()
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False
            elif evento.type == pygame.KEYDOWN:
                if self.fin_timer is not None:
                    if evento.key == pygame.K_F3:
                        self.partida.estado = "principal"
                    continue
                if self.pausado:
                    if evento.key == pygame.K_ESCAPE or evento.key == pygame.K_RETURN:
                        self.pausado = False
                        self.held.clear()
                        self.reproducir_efecto("iniciar")
                    elif evento.key == pygame.K_q:
                        self._registrar_abandono()
                        self.partida.estado = "principal"
                    continue
                if evento.key == pygame.K_ESCAPE:
                    self.pausado = True
                    self.held.clear()
                    self.reproducir_efecto("cancelar")
                    continue
                self.pressed.add(evento.key)
                self.held.add(evento.key)
                if evento.key == pygame.K_F3:
                    self._registrar_abandono()
                    self.partida.estado = "principal"
                if pygame.K_1 <= evento.key <= pygame.K_4:
                    self.difficulty = ("easy", "normal", "hard", "very_hard")[evento.key - pygame.K_1]
                    self._reiniciar_temporizadores_entidad()
                    if self.persistencia:
                        self.persistencia.actualizar_dificultad_combate(
                            self.difficulty
                        )
                if evento.key == pygame.K_x:
                    self.revivir_jugador()
            elif evento.type == pygame.KEYUP:
                self.held.discard(evento.key)

    def cambiar_estado(self, fighter, state):
        if fighter.state == state:
            return False
        if fighter.hitstun > 0 and state not in ("hitstun", "tumble", "defeated"):
            return False
        data = self.datos["states"][state]
        if state == "special" and fighter.super < data.get("bar_use", 0):
            return False
        if state == "special":
            fighter.super -= data["bar_use"]
            self.projectiles.append({
                "x": fighter.x + (70 if fighter.facing > 0 else -30),
                "y": fighter.y - 75,
                "vx": fighter.facing * 8,
                "vy": 0,
                "life": 120,
                "owner": fighter,
                "hit": set(),
                "hitbox": 24,
                "impacto_audio": None,
                # NUEVO: todos los proyectiles usan la misma animación.
                "animacion": "proyectil_violeta",
            })
        fighter.state = state
        fighter.state_time = 0
        fighter.blocking = state in ("block", "crouch")
        fighter.parrying = state == "parry"
        fighter.sin_golpe_cuerpo = False  # se reactiva explícitamente solo cuando hace falta
        if state in ("jab", "strong", "special"):
            self.attack_sequence += 1
            fighter.attack_id = f"{id(fighter)}-{self.attack_sequence}"
            fighter.hit_victims.clear()
        return True

    def revivir_jugador(self):
        if self.player.health <= 0 and self.player.revive:
            self.player.health = 1000
            self.player.hitstun = 0
            self.player.hitstop = 0
            self.player.vx = 0
            self.player.vy = 0
            self.player.revive = False
            self.player.grounded = True
            self.player.y = self.player.suelo
            self.cambiar_estado(self.player, "idle")

    def actualizar_movimiento(self):
        if self.pausado:
            return
        if self.fin_timer is not None:
            self.fin_timer -= 1
            if self.fin_timer <= 0:
                self.partida.estado = "principal"
            return

        keys = self.held
        if self.player.hitstop <= 0:
            if self.player.hitstun <= 0:
                ocupado = self.player.state in self.ESTADOS_OCUPADO
                aereo = self.player.state in ("jump", "tumble")
                moving = False

                if not ocupado:
                    if keys & {
                        self._tecla("mover_izquierda"),
                        self._tecla("mover_izquierda_alt"),
                    }:
                        self.player.vx = -COMBATE_VELOCIDAD
                        self.player.facing = -1
                        moving = True
                        if not aereo:
                            self.cambiar_estado(self.player, "run")
                    elif keys & {
                        self._tecla("mover_derecha"),
                        self._tecla("mover_derecha_alt"),
                    }:
                        self.player.vx = COMBATE_VELOCIDAD
                        self.player.facing = 1
                        moving = True
                        if not aereo:
                            self.cambiar_estado(self.player, "run")
                    else:
                        self.player.vx = 0
                        if self.player.state == "run":
                            self.cambiar_estado(self.player, "idle")

                    if self._tecla("bloquear") in keys:
                        if self.cambiar_estado(self.player, "block"):
                            self.reproducir_efecto("bloqueo")
                    elif self._tecla("agacharse") in keys:
                        self.cambiar_estado(self.player, "crouch")
                    else:
                        if self.player.state == "block" or self.player.state == "crouch":
                            self.cambiar_estado(self.player, "idle")
                    if self._tecla("parry") in self.pressed:
                        if self.cambiar_estado(self.player, "parry"):
                            self.reproducir_efecto("bloqueo")
                    if self._tecla("ataque_ligero") in self.pressed:
                        self.player.vx = 0
                        if self.cambiar_estado(self.player, "jab"):
                            self.reproducir_efecto("ataque")
                    elif self._tecla("ataque_fuerte") in self.pressed:
                        self.player.vx = 0
                        if self.cambiar_estado(self.player, "strong"):
                            self.reproducir_efecto("ataque")
                    elif self._tecla("especial") in self.pressed:
                        self.player.vx = 0
                        if self.cambiar_estado(self.player, "special"):
                            self.reproducir_efecto("ataque")
                    if self.pressed & {
                        self._tecla("saltar"),
                        self._tecla("saltar_alt"),
                    }:
                        if self.player.saltos_usados < 2:
                            altura_salto = (
                                SALTO_ALTURA
                                if self.player.saltos_usados == 0
                                else SALTO_DOBLE_ALTURA
                            )
                            self.player.saltos_usados += 1
                            self.player.grounded = False
                            self.player.vy = -altura_salto
                            self.cambiar_estado(self.player, "jump")
                            self.reproducir_efecto("salto")

                self.mascota_movimiento = moving

        self.actualizar_entidad()
        self.actualizar_fisica()
        self.resolver_combate()
        self._actualizar_empuje(keys)
        self.actualizar_estado(self.player)
        self.actualizar_estado(self.enemy)
        if self.player.health <= 0 or self.enemy.health <= 0:
            if self.fin_timer is None:
                self.fin_timer = 150
                self.held.clear()
                resultado = (
                    "victoria" if self.enemy.health <= 0 else "derrota"
                )
                if self.persistencia:
                    recompensa = self.persistencia.finalizar_combate(
                        resultado,
                        self.player.health,
                        self.enemy.health,
                    )
                else:
                    recompensa = (
                        COMBATE_RECOMPENSA_VICTORIA
                        if resultado == "victoria"
                        else 0
                    )
                if recompensa:
                    self.partida.dinero += recompensa
                self._registrar_resultado_batalla()

        self.mascota_pocision_X = self.player.x
        self.mascota_pocision_Y = self.player.y
        self.mascota_direccion = "run_izquierda_mascota" if self.player.facing < 0 else "run_derecha_mascota"
        self.mascota_bloqueando = self.player.blocking
        self.mascota_accion = None if self.player.state not in ("jab", "strong", "special") else (
            "ataque" if self.player.state == "jab" else "ataque"
        )

    def _registrar_abandono(self):
        if self.persistencia and self.persistencia.combate_id is not None:
            self.persistencia.finalizar_combate(
                "abandonado",
                self.player.health,
                self.enemy.health,
            )
        self._registrar_resultado_batalla()

    def _registrar_resultado_batalla(self):
        if self.batalla_resuelta:
            return
        self.partida.vida = round(self.player.health / 10)
        self.partida.mascota.ensuciar(30)
        self.batalla_resuelta = True

    def actualizar_entidad(self):
        """
        Reemplaza al viejo actualizar_ia(). La entidad NO camina ni pelea
        cuerpo a cuerpo como un rival normal: reutiliza la skin/animaciones
        del propio personaje (ver obtener_animacion en la vista, que ya usa
        las mismas claves "_mascota" para cualquier Fighter) pero se
        comporta distinto: se teletransporta por la arena y lanza
        proyectiles, con un bloqueo ocasional si la atacas de cerca.
        Sigue teniendo vida y hitbox normal, así que puedes golpearla
        cuerpo a cuerpo cuando logres acercarte.
        """
        entidad = self.enemy
        if entidad.health <= 0 or self.player.health <= 0:
            return
        if entidad.hitstun > 0 or entidad.hitstop > 0:
            return

        cfg = self.ENTIDAD_CONFIG[self.difficulty]
        entidad.facing = 1 if self.player.x > entidad.x else -1

        # Si está en medio de un lanzamiento, deja que termine solo (su
        # duración la controla el "dur" del estado en guerrero.json).
        if entidad.state in ("jab", "strong", "special"):
            return

        # Si está bloqueando, cuenta su propia ventana de bloqueo y luego
        # vuelve a idle (antes "block" no tenía quien lo revirtiera aquí).
        if entidad.state == "block":
            self.entidad_timer_bloqueo -= 1
            if self.entidad_timer_bloqueo <= 0:
                self.cambiar_estado(entidad, "idle")
            return

        self.entidad_timer_teleport -= 1
        self.entidad_timer_ataque -= 1
        self.entidad_timer_aereo -= 1
        distancia = abs(self.player.x - entidad.x)

        # Bloqueo reactivo si el jugador golpea de cerca.
        if self.player.state in ("jab", "strong") and distancia < 160 and random.random() < cfg["prob_bloqueo"]:
            self.cambiar_estado(entidad, "block")
            self.entidad_timer_bloqueo = COMBATE_ANIMACION_BLOQUEO_TICKS
            self.reproducir_efecto("bloqueo")
            return

        if self.entidad_timer_teleport <= 0:
            self.entidad_timer_teleport = cfg["cooldown_teleport"]
            self._teletransportar_entidad(entidad)
            return

        if self.entidad_timer_aereo <= 0:
            self.entidad_timer_aereo = cfg["cooldown_aereo"]
            if not self.evitar_ataques_aereos:
                self._lanzar_ataque_aereo(cfg)
                return

        if self.entidad_timer_ataque <= 0:
            self.entidad_timer_ataque = cfg["cooldown_ataque"]
            self._lanzar_proyectiles_entidad(entidad, cfg)
            return

        if entidad.state != "idle":
            self.cambiar_estado(entidad, "idle")

    def _teletransportar_entidad(self, entidad):
        paso = 120
        candidatos = []
        x = 40
        while x <= ANCHO - 160:
            candidatos.append(x)
            x += paso
        lejos = [
            c
            for c in candidatos
            if abs(c - self.player.x) > 140 and c != entidad.x
        ]
        destinos = lejos or [c for c in candidatos if c != entidad.x] or candidatos
        entidad.x = random.choice(destinos)
        entidad.facing = 1 if self.player.x > entidad.x else -1
        entidad.vx = 0
        entidad.hitstun = 0
        self.enemy_edge_hits = 0
        self.agregar_efecto("pulso", entidad.x + 40, entidad.y - 65, (100, 255, 120), 22)
        self.cambiar_estado(entidad, "idle")

    def _lanzar_ataque_aereo(self, cfg):
        self.enemy.state = "special"
        self.enemy.state_time = 0
        self.enemy.attack_id = None
        self.enemy.sin_golpe_cuerpo = True
        if getattr(self.partida, "dialogo_personaje_id", "") == "espectro_mental":
            self.projectiles.append({
                "x": self.player.x + 40,
                "y": 92,
                "vx": 0,
                "vy": 5,
                "life": 120,
                "delay": self.SPECTRO_RETRASO_ATAQUE_AEREO,
                "owner": self.enemy,
                "hit": set(),
                "hitbox": 24,
                "tipo": "espectro",
                "impacto_audio": "fuego_impactado",
                "animacion": "proyectil_violeta",
            })
            self.reproducir_efecto("fuego_lanzamiento")
            return

        centro = self.player.x + 40
        cantidad = min(3, max(1, cfg["proyectiles"]))
        offsets = [0] if cantidad == 1 else (
            [-28, 28] if cantidad == 2 else [-45, 0, 45]
        )
        for offset in offsets:
            self.projectiles.append({
                "x": max(24, min(ANCHO - 24, centro + offset)),
                "y": 92,
                "vx": 0,
                "vy": 9,
                "life": 120,
                "warning": 38,
                "owner": self.enemy,
                "hit": set(),
                "tipo": "aereo",
                "impacto_audio": "cristal_impactando",
                "animacion": "proyectil_violeta",
            })
        self.reproducir_efecto("cristal_lanzado")

    def _lanzar_proyectiles_entidad(self, entidad, cfg):
        entidad.vx = 0
        # Reutiliza la animación de ataque ("strong") para que se vea el
        # gesto de lanzar, pero marcada como sin golpe cuerpo a cuerpo: el
        # daño de este ataque viene solo de los proyectiles, no del hitbox
        # (si no, un lanzamiento de cerca golpearía DOS veces).
        self.cambiar_estado(entidad, "strong")
        entidad.sin_golpe_cuerpo = True
        es_spectro = (
            getattr(self.partida, "dialogo_personaje_id", "")
            == "espectro_mental"
        )
        self.reproducir_efecto("fuego_lanzamiento")
        separacion_vertical = 55
        for i in range(cfg["proyectiles"]):
            self.projectiles.append({
                "x": entidad.x + (
                    70 if entidad.facing > 0 else 10 if es_spectro else -30
                ),
                "y": entidad.y - (
                    self.SPECTRO_ALTURA_PROYECTIL if es_spectro else 75
                ) - i * separacion_vertical,
                "vx": entidad.facing * (
                    2.5 if es_spectro else cfg["velocidad"]
                ),
                "vy": 0,
                "life": 300 if es_spectro else 160,
                **(
                    {
                        "delay": self.SPECTRO_RETRASO_PROYECTIL,
                        "hitbox": 28,
                    }
                    if es_spectro
                    else {}
                ),
                "owner": entidad,
                "hit": set(),
                **({"hitbox": 12} if not es_spectro else {}),
                "tipo": "espectro" if es_spectro else "fuego",
                "impacto_audio": "fuego_impactado",
                "animacion": "proyectil_violeta",
            })

    def actualizar_fisica(self):
        for fighter in self.players:
            if fighter.hitstop > 0:
                fighter.hitstop -= 1
                continue
            if fighter.hitstun > 0:
                fighter.hitstun -= 1
            fighter.vy += GRAVEDAD
            fighter.x += fighter.vx
            fighter.y += fighter.vy
            fighter.x = max(40, min(ANCHO - 160, fighter.x))
            if fighter.y >= fighter.suelo:
                fighter.y = fighter.suelo
                fighter.vy = 0
                fighter.grounded = True
                fighter.saltos_usados = 0
                if fighter.state in ("jump", "tumble"):
                    self.cambiar_estado(fighter, "idle")

        for proyectil in list(self.projectiles):
            if proyectil.get("warning", 0) > 0:
                proyectil["warning"] -= 1
                continue
            if proyectil.get("delay", 0) > 0:
                proyectil["delay"] -= 1
                continue
            proyectil["x"] += proyectil["vx"]
            proyectil["y"] += proyectil.get("vy", 0)
            proyectil["life"] -= 1
            objetivo = self.enemy if proyectil["owner"] is self.player else self.player
            tam = int(proyectil.get("hitbox", 24 * proyectil.get("escala", 1.0)))
            bola = pygame.Rect(0, 0, tam, tam)
            bola.center = (int(proyectil["x"]), int(proyectil["y"]))
            if bola.colliderect(self.fighter_rect(objetivo)):
                proyectil["life"] = 0
                if objetivo.health > 0:
                    daño = (
                        self.ENTIDAD_CONFIG[self.difficulty]["daño_proyectil"]
                        if proyectil["owner"] is self.enemy
                        else 90
                    )
                    if (
                        proyectil["owner"] is self.player
                        and self.bono_pay_activo
                    ):
                        daño = int(daño * 1.3)
                    objetivo.health = max(0, objetivo.health - daño)
                    if objetivo.health <= 0:
                        self.derrotar_fighter(objetivo, proyectil["vx"])
                    else:
                        objetivo.hitstun = 18
                        objetivo.vx = proyectil["vx"] if proyectil["vx"] else (
                            3 if proyectil["x"] >= objetivo.x + 40 else -3
                        )
                        self.cambiar_estado(objetivo, "hitstun")
                    self.agregar_efecto(
                        "impacto",
                        proyectil["x"],
                        proyectil["y"],
                        (100, 255, 90) if proyectil.get("tipo") == "aereo" else (255, 190, 80),
                        20,
                    )
                    if proyectil.get("impacto_audio"):
                        self.reproducir_efecto(proyectil["impacto_audio"])
                    if (
                        proyectil["owner"] is self.player
                        and objetivo is self.enemy
                    ):
                        self._registrar_golpe_en_borde()
            if (
                proyectil["life"] > 0
                and proyectil.get("tipo") == "aereo"
                and proyectil["y"] >= objetivo.suelo - 12
            ):
                proyectil["life"] = 0
                self.reproducir_efecto(proyectil["impacto_audio"])
                self.agregar_efecto(
                    "impacto",
                    proyectil["x"],
                    objetivo.suelo - 12,
                    (150, 230, 255),
                    20,
                )
            if proyectil["life"] <= 0 or proyectil["x"] < -40 or proyectil["x"] > ANCHO + 40:
                self.projectiles.remove(proyectil)

        if self.player.health <= 0 or self.enemy.health <= 0:
            self.projectiles.clear()

        for efecto in self.efectos:
            efecto["vida"] -= 1
        self.efectos[:] = [efecto for efecto in self.efectos if efecto["vida"] > 0]

        if abs(self.player.x - self.enemy.x) < 82:
            separacion = 82 - abs(self.player.x - self.enemy.x)
            if self.player.x < self.enemy.x:
                self.player.x -= separacion / 2
                self.enemy.x += separacion / 2
            else:
                self.player.x += separacion / 2
                self.enemy.x -= separacion / 2

    def fighter_rect(self, fighter):
        alto = 144 if fighter is self.enemy else 128
        return pygame.Rect(int(fighter.x), int(fighter.y - alto), 80, alto)

    def hitbox_rect(self, fighter):
        rect = self.fighter_rect(fighter)
        if fighter.facing > 0:
            return pygame.Rect(rect.right - 10, rect.y + 35, 85, 45)
        return pygame.Rect(rect.x - 75, rect.y + 35, 85, 45)

    def resolver_combate(self):
        for atacante in self.players:
            # "special" ya genera su propio proyectil (ver cambiar_estado) y
            # cualquier estado marcado "sin_golpe_cuerpo" (el lanzamiento de
            # la entidad) solo debe dañar por proyectil, no por hitbox.
            if (
                atacante.health <= 0
                or atacante.hitstop > 0
                or atacante.state not in ("jab", "strong")
                or atacante.sin_golpe_cuerpo
            ):
                continue
            data = self.datos["states"][atacante.state]
            inicio = 3
            fin = data["dur"] - 3
            if not (inicio <= atacante.state_time <= fin):
                continue
            defensor = self.enemy if atacante is self.player else self.player
            if defensor.health <= 0:
                continue
            if defensor.hit_victims is None:
                defensor.hit_victims = set()
            if atacante.attack_id in defensor.hit_victims:
                continue
            if self.hitbox_rect(atacante).colliderect(self.fighter_rect(defensor)):
                defensor.hit_victims.add(atacante.attack_id)
                blocking = defensor.blocking and defensor.facing == -atacante.facing
                parrying = defensor.parrying and defensor.state_time <= self.VENTANA_PARRY
                if parrying:
                    tipo = "PARRY"
                    damage = 0
                elif blocking:
                    tipo = "BLOCK"
                    damage = max(5, int(data["damage"] * 0.15))
                else:
                    tipo = "HIT"
                    damage = self.aplicar_scaling(atacante, data)
                if (
                    atacante is self.player
                    and self.bono_pay_activo
                    and tipo == "BLOCK"
                ):
                    damage = int(damage * 1.3)

                defensor.health = max(0, defensor.health - damage)
                self.agregar_efecto(
                    "tajo" if tipo == "HIT" else "pulso",
                    defensor.x + 40,
                    defensor.y - 65,
                    (100, 255, 100) if tipo == "PARRY" else (255, 220, 100),
                    18,
                )
                atacante.super = min(240, atacante.super + (12 if tipo == "HIT" else 18))
                defensor.super = min(240, defensor.super + (8 if tipo == "BLOCK" else 6))
                defensor.hitstop = data["hitstop"]
                atacante.hitstop = data["hitstop"]

                if tipo != "PARRY":
                    defensor.hitstun = data["hitstun"]
                    defensor.vx = atacante.facing * data["knockback"]
                    if defensor.health <= 0:
                        self.derrotar_fighter(defensor, atacante.facing * 12)
                    else:
                        self.cambiar_estado(defensor, "hitstun")
                else:
                    atacante.hitstun = 16
                if (
                    atacante is self.player
                    and defensor is self.enemy
                    and tipo == "HIT"
                ):
                    self._registrar_golpe_en_borde()

    def _registrar_golpe_en_borde(self):
        esta_en_borde = (
            self.enemy.x <= 96 or self.enemy.x >= ANCHO - 216
        )
        if not esta_en_borde:
            self.enemy_edge_hits = 0
            return
        self.enemy_edge_hits += 1
        if self.enemy_edge_hits > 2:
            self._teletransportar_entidad(self.enemy)

    def _actualizar_empuje(self, keys):
        distancia = self.enemy.x - self.player.x
        empuja_hacia_derecha = (
            self.enemy.x >= ANCHO - 216
            and distancia > 0
            and bool(
                keys
                & {
                    self._tecla("mover_derecha"),
                    self._tecla("mover_derecha_alt"),
                }
            )
        )
        empuja_hacia_izquierda = (
            self.enemy.x <= 96
            and distancia < 0
            and bool(
                keys
                & {
                    self._tecla("mover_izquierda"),
                    self._tecla("mover_izquierda_alt"),
                }
            )
        )
        intentando_empujar = (
            abs(distancia) <= 150
            and (empuja_hacia_derecha or empuja_hacia_izquierda)
        )
        if not intentando_empujar:
            self.empuje_timer = 0
            self.empuje_orbe_disparada = False
            return
        if self.empuje_orbe_disparada:
            return

        self.empuje_timer += 1
        if self.empuje_timer < 60:
            return

        direccion_alejamiento = -1 if distancia > 0 else 1
        self.agregar_efecto(
            "orbe_empuje",
            self.enemy.x + 40,
            self.enemy.y - 70,
            (100, 210, 255),
            30,
        )
        self.reproducir_efecto("bloqueo")
        self.player.vx = direccion_alejamiento * 13
        self.player.vy = -5
        self.player.grounded = False
        self.player.hitstun = 24
        self.cambiar_estado(self.player, "tumble")
        self.empuje_orbe_disparada = True

    def derrotar_fighter(self, fighter, knockback):
        self.cambiar_estado(fighter, "defeated")
        fighter.vx = knockback
        fighter.vy = -8
        fighter.grounded = False
        self.reproducir_efecto("victoria" if fighter is self.enemy else "derrota")

    def aplicar_scaling(self, atacante, data):
        atacante.combo_timer = 90
        atacante.combo += 1
        strength = data["strength"]
        minima = {"super": 0.5, "special": 0.2, "light": 0.1, "medium": 0.1, "heavy": 0.1}[strength]
        reduction = {"super": 0.10, "special": 0.10, "light": 0.08, "medium": 0.09, "heavy": 0.10}[strength]
        scaling = max(minima, 1.0 - (atacante.combo - 1) * reduction)
        damage = int(data["damage"] * scaling)
        if atacante is self.player and self.bono_pay_activo:
            damage = int(damage * 1.3)
        return damage

    def actualizar_estado(self, fighter):
        if fighter.combo_timer > 0:
            fighter.combo_timer -= 1
        else:
            fighter.combo = 0
        if fighter.state == "hitstun" and fighter.hitstun <= 0:
            fighter.state = "idle"
            fighter.state_time = 0
            fighter.blocking = False
            fighter.parrying = False
            return
        fighter.state_time += 1
        dur = self.duracion_estado(fighter)
        if fighter.state_time >= dur:
            if fighter.state not in ("idle", "run", "crouch", "block", "hitstun", "defeated"):
                fighter.state_time = 0
                fighter.state = "idle"
                fighter.attack_id = None
                fighter.sin_golpe_cuerpo = False

    def duracion_estado(self, fighter):
        duracion = self.datos["states"].get(fighter.state, {"dur": 8})["dur"]
        if (
            fighter is self.enemy
            and getattr(self.partida, "dialogo_personaje_id", "")
            == "espectro_mental"
        ):
            if fighter.state == "special":
                return self.SPECTRO_DURACION_ATAQUE_AEREO
            if fighter.state in ("jab", "strong"):
                return self.SPECTRO_DURACION_ATAQUE
        return duracion