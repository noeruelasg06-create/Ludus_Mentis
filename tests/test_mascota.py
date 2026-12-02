import unittest
import pygame

from controlador.principal_controller import PrincipalController
from modelo.mascota import Mascota
from modelo.partida import Partida


class MascotaTests(unittest.TestCase):
    def test_descansar_inicia_fundido_y_sonido_de_victoria(self):
        partida = Partida()
        partida.habitacion = "habitacion"
        partida.vida = 50

        class VistaFalsa:
            def __init__(self):
                self.fundido_iniciado = False
                self.btn_acciones = {
                    "Descansar": pygame.Rect(10, 10, 100, 40),
                }

            def iniciar_fundido_negro(self):
                self.fundido_iniciado = True

        class RecursosFalsos:
            def __init__(self):
                self.efecto = None

            def reproducir_efecto(self, nombre):
                self.efecto = nombre

        vista = VistaFalsa()
        recursos = RecursosFalsos()
        controlador = PrincipalController(partida, vista, recursos)

        controlador._procesar_accion(pygame.Rect(10, 10, 100, 40).center)

        self.assertTrue(vista.fundido_iniciado)
        self.assertEqual(recursos.efecto, "victoria")
        self.assertEqual(partida.vida, 55)

    def test_suciedad_inicial_y_cantidad_de_manchas_por_rango(self):
        self.assertEqual(Mascota().dirtiness, 100)

        for suciedad, cantidad in (
            (0, 0),
            (1, 1),
            (19, 1),
            (20, 2),
            (39, 2),
            (40, 3),
            (59, 3),
            (60, 4),
            (79, 4),
            (80, 5),
            (100, 5),
        ):
            with self.subTest(suciedad=suciedad):
                mascota = Mascota(suciedad)
                self.assertEqual(mascota.cantidad_manchas, cantidad)
                self.assertEqual(len(mascota.manchas), cantidad)

    def test_limpiar_y_enjuagar_actualiza_suciedad_y_espuma(self):
        mascota = Mascota()
        primera_mancha = mascota.manchas[0]

        self.assertTrue(mascota.limpiar_mancha(primera_mancha))
        self.assertEqual(mascota.dirtiness, 79)
        self.assertEqual(len(mascota.manchas), 4)
        self.assertEqual(mascota.burbujas, [primera_mancha])
        self.assertFalse(mascota.limpiar_mancha(primera_mancha))

        mascota.enjuagar()
        self.assertEqual(mascota.dirtiness, 0)
        self.assertEqual(mascota.manchas, [])
        self.assertEqual(mascota.burbujas, [])

    def test_volver_a_ensuciar_regenera_manchas_sin_espuma_anterior(self):
        mascota = Mascota()
        mascota.enjuagar()
        mascota.ensuciar(20)

        self.assertEqual(mascota.dirtiness, 20)
        self.assertEqual(mascota.cantidad_manchas, 2)
        self.assertEqual(len(mascota.manchas), 2)
        self.assertEqual(mascota.burbujas, [])


if __name__ == "__main__":
    unittest.main()
