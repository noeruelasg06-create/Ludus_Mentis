import pygame

from pathlib import Path

from recursos.constantes import (
    ANCHO,
    ALTO,
    FONDO,
    FONDO_2,
    FONDO_3,
    FONDO_COMBATE,
    FONDOS_PRINCIPAL,
)


class GestorRecursos:

    def __init__(self):

        self.ruta = Path(__file__).resolve().parent.parent

        # Cargar fondo
        self.fondo = pygame.image.load(
            str(self.ruta / FONDO)
        ).convert()

        self.fondo = pygame.transform.scale(
            self.fondo, (ANCHO, ALTO)
        )

        self.fondo_2 = pygame.image.load(
            str(self.ruta / FONDO_2)
        ).convert()

        self.fondo_2 = pygame.transform.scale(
            self.fondo_2, (ANCHO, ALTO)
        )

        self.fondo_3 = pygame.image.load(
            str(self.ruta / FONDO_3)
        ).convert()

        self.fondo_3 = pygame.transform.scale(
            self.fondo_3, (ANCHO, ALTO)
        )

        fondo_combate = pygame.image.load(
            str(self.ruta / FONDO_COMBATE)
        ).convert_alpha()
        escala_fondo = max(
            ANCHO / fondo_combate.get_width(),
            ALTO / fondo_combate.get_height(),
        )
        tamano_fondo = (
            round(fondo_combate.get_width() * escala_fondo),
            round(fondo_combate.get_height() * escala_fondo),
        )
        fondo_combate = pygame.transform.scale(fondo_combate, tamano_fondo)
        recorte_x = (tamano_fondo[0] - ANCHO) // 2
        recorte_y = (tamano_fondo[1] - ALTO) // 2
        self.fondo_combate = fondo_combate.subsurface(
            (recorte_x, recorte_y, ANCHO, ALTO)
        ).copy()

        self.fondos_principal = {
            habitacion: pygame.transform.scale(
                pygame.image.load(str(self.ruta / ruta)).convert(),
                (ANCHO, ALTO),
            )
            for habitacion, ruta in FONDOS_PRINCIPAL.items()
        }

        self.items = {
            "suciedad": self.cargar_item(("item_suciedad.png",), (28, 28)),
            "burbujas": self.cargar_item(
                ("item_burbujas.png", "burbujas.png"), (28, 28)
            ),
            "jabon": self.cargar_item(("item_jabon.png",), (76, 76)),
            "ducha_0": self.cargar_item(("item_ducha_0.png",), (76, 76)),
            "ducha_1": self.cargar_item(("item_ducha_1.png",), (76, 76)),
            "harina": self.cargar_item(("item_harina.png",), (72, 72)),
            "huevo": self.cargar_item(("item_huevo.png",), (72, 72)),
            "manzana": self.cargar_item(("item_manzana.png",), (72, 72)),
            "leche": self.cargar_item(("item_leche.png",), (72, 72)),
            "pay_manzana": self.cargar_item(
                ("item_pie_manzana.png",), (84, 84)
            ),
        }

        carpeta_audio = self.ruta / "assets" / "audio"
        self.efectos = {
            nombre: pygame.mixer.Sound(
                str(carpeta_audio / "efectos" / f"{nombre}.wav")
            )
            for nombre in (
                "boton",
                "cancelar",
                "iniciar",
                "ataque",
                "fuego_lanzamiento",
                "fuego_impactado",
                "cristal_lanzado",
                "cristal_impactando",
                "salto",
                "bloqueo",
                "victoria",
                "derrota",
            )
        }
        self.archivos_musica = {
            "inicio": carpeta_audio / "musica" / "inicio.ogg",
            "principal": carpeta_audio / "musica" / "principal_fondo.wav",
            "combate": carpeta_audio / "musica" / "lucha.wav",
        }
        self.musica_actual = None
        self.volumen = 0.5
        self.set_volumen(self.volumen)

        # Animaciones
        self.animaciones = {
            "idle_derecha_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2),
            "idle_izquierda_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2,True),

            "run_derecha_mascota": self.cargar_frames("a/Warrior_Run.png", 6,2),
            "run_izquierda_mascota": self.cargar_frames("a/Warrior_Run.png", 6,2,True),
            "salto_derecha_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2),
            "salto_izquierda_mascota": self.cargar_frames("a/guerrero_idle.png", 8,2,True),
            "ataque_derecha_mascota": self.cargar_frames("a/Warrior_Attack1.png", 4,2),
            "ataque_izquierda_mascota": self.cargar_frames("a/Warrior_Attack1.png",4 ,2,True),
            "bloqueo_derecha_mascota": self.cargar_frames("a/guerrero_defensa.png", 6,2),
            "bloqueo_izquierda_mascota": self.cargar_frames("a/guerrero_defensa.png", 6,2,True),
            "flama_proyectil": self.cargar_frames("flama_proyectil.png", 7,2),
            "lancer_idle": self.cargar_frames("Lancer/Lancer_Idle.png", 12),
            "lancer_run": self.cargar_frames("Lancer/Lancer_Run.png", 6),
            "lancer_attack": self.cargar_frames("Lancer/Lancer_Right_Attack.png", 3),
            "lancer_defence": self.cargar_frames("Lancer/Lancer_Right_Defence.png", 6),

        }
        self.animaciones["idle_mascota"] = self.animaciones["idle_derecha_mascota"]

    def reproducir_efecto(self, nombre):
        self.efectos[nombre].play()

    def reproducir_musica(self, nombre):
        if self.musica_actual == nombre and pygame.mixer.music.get_busy():
            return

        pygame.mixer.music.load(str(self.archivos_musica[nombre]))
        pygame.mixer.music.set_volume(self.volumen)
        pygame.mixer.music.play(-1)
        self.musica_actual = nombre

    def detener_musica(self):
        pygame.mixer.music.stop()
        self.musica_actual = None

    def set_volumen(self, volumen):
        self.volumen = max(0.0, min(1.0, volumen))
        for efecto in self.efectos.values():
            efecto.set_volume(self.volumen)
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(self.volumen)

    def cargar_frames(self, nombre, cantidad, escala=1, voltear=False):

        hoja = pygame.image.load(
            str(self.ruta / "assets" / nombre)
        ).convert_alpha()

        ancho_frame = hoja.get_width() // cantidad
        alto_frame = hoja.get_height()

        frames = []

        for indice in range(cantidad):
            rect = pygame.Rect(
                indice * ancho_frame, 0, ancho_frame, alto_frame
            )

            frame = hoja.subsurface(rect).copy()

            if escala != 1:
                frame = pygame.transform.scale(
                    frame,
                    (int(ancho_frame * escala), int(alto_frame * escala))
                )

            if voltear:
                frame = pygame.transform.flip(frame, True, False)

            frames.append(frame)

        return frames

    def cargar_item(self, nombres, tamaño):
        for nombre in nombres:
            ruta = self.ruta / "assets" / "items" / nombre
            if not ruta.is_file():
                continue

            imagen = pygame.image.load(str(ruta)).convert_alpha()
            limites = imagen.get_bounding_rect()
            if limites.width == 0 or limites.height == 0:
                return None

            imagen = imagen.subsurface(limites).copy()
            escala = min(
                tamaño[0] / imagen.get_width(),
                tamaño[1] / imagen.get_height(),
            )
            dimensiones = (
                max(1, int(imagen.get_width() * escala)),
                max(1, int(imagen.get_height() * escala)),
            )
            imagen = pygame.transform.smoothscale(imagen, dimensiones)

            lienzo = pygame.Surface(tamaño, pygame.SRCALPHA)
            lienzo.blit(
                imagen,
                (
                    (tamaño[0] - dimensiones[0]) // 2,
                    (tamaño[1] - dimensiones[1]) // 2,
                ),
            )
            return lienzo

        return None
