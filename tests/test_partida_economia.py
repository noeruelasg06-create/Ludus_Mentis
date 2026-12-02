import unittest

import pygame

from controlador.combate_controller import CombateController
from controlador.principal_controller import PrincipalController
from modelo.partida import Partida


class PartidaEconomiaTests(unittest.TestCase):
    def test_dinero_inicia_en_100_y_se_acota(self):
        partida = Partida()

        self.assertEqual(partida.dinero, 100)
        partida.dinero = -10
        self.assertEqual(partida.dinero, 0)
        partida.dinero = 1000000
        self.assertEqual(partida.dinero, 999999)

    def test_comprar_descuenta_dinero_y_no_permite_comprar_pay(self):
        partida = Partida()

        self.assertTrue(partida.comprar_item("harina"))
        self.assertEqual(partida.dinero, 98)
        self.assertEqual(partida.inventario["harina"], 1)

        partida.dinero = 1
        self.assertFalse(partida.comprar_item("harina"))
        self.assertEqual(partida.inventario["harina"], 1)
        with self.assertRaises(ValueError):
            partida.comprar_item("pay_manzana")

    def test_receta_solo_consume_ingredientes_si_estan_completos(self):
        partida = Partida()
        partida.inventario.update(
            {"huevo": 1, "leche": 1, "manzana": 1, "harina": 0}
        )

        self.assertFalse(partida.crear_pay_manzana())
        self.assertEqual(partida.inventario["huevo"], 1)
        self.assertEqual(partida.inventario["leche"], 1)
        self.assertEqual(partida.inventario["manzana"], 1)
        self.assertEqual(partida.inventario["pay_manzana"], 0)

        partida.inventario["harina"] = 1
        self.assertTrue(partida.crear_pay_manzana())
        self.assertEqual(partida.inventario["pay_manzana"], 1)
        for ingrediente in partida.INGREDIENTES_PAY:
            self.assertEqual(partida.inventario[ingrediente], 0)

    def test_comer_descuenta_unidad_incluyendo_pay(self):
        partida = Partida()
        partida.inventario.update({"pay_manzana": 1, "manzana": 1, "leche": 1})

        self.assertTrue(partida.comer_item("pay_manzana"))
        self.assertEqual(partida.inventario["pay_manzana"], 0)
        self.assertEqual(partida.vida, 100)
        partida.vida = 0
        self.assertTrue(partida.comer_item("manzana"))
        self.assertEqual(partida.vida, 10)
        self.assertTrue(partida.comer_item("leche"))
        self.assertEqual(partida.vida, 20)
        self.assertFalse(partida.comer_item("pay_manzana"))

    def test_comida_y_descanso_recuperan_vida_sin_superar_el_maximo(self):
        partida = Partida()
        partida.vida = 30
        partida.inventario.update(
            {"manzana": 1, "leche": 1, "pay_manzana": 1}
        )

        self.assertTrue(partida.comer_item("manzana"))
        self.assertEqual(partida.vida, 40)
        self.assertTrue(partida.comer_item("leche"))
        self.assertEqual(partida.vida, 50)
        self.assertTrue(partida.comer_item("pay_manzana"))
        self.assertEqual(partida.vida, 100)
        partida.descansar()
        self.assertEqual(partida.vida, 100)

    def test_pay_activa_bono_no_acumulable_para_un_solo_combate(self):
        partida = Partida()
        partida.vida = 0
        partida.inventario["pay_manzana"] = 2
        self.assertTrue(partida.comer_item("pay_manzana"))
        self.assertTrue(partida.comer_item("pay_manzana"))
        self.assertEqual(partida.vida, 100)
        self.assertTrue(partida.bono_pay_pendiente)

        controller = CombateController(partida)
        controller.reiniciar_pelea()
        self.assertTrue(controller.bono_pay_activo)
        self.assertFalse(partida.bono_pay_pendiente)
        self.assertEqual(
            controller.aplicar_scaling(
                controller.player,
                {"damage": 100, "strength": "light"},
            ),
            130,
        )

        controller.projectiles.append(
            {
                "x": controller.enemy.x + 40,
                "y": controller.enemy.y - 70,
                "vx": 0,
                "vy": 0,
                "life": 10,
                "owner": controller.player,
                "hitbox": 24,
            }
        )
        controller.actualizar_fisica()
        self.assertEqual(controller.enemy.health, 883)

        controller.reiniciar_pelea()
        self.assertFalse(controller.bono_pay_activo)

    def test_combatir_sin_vida_muestra_mensaje_y_no_cambia_estado(self):
        partida = Partida()
        partida.estado = "principal"
        partida.vida = 0

        class VistaFalsa:
            btn_acciones = {
                "Combatir": pygame.Rect(10, 10, 100, 40),
            }
            mensaje = ""

            def mostrar_mensaje(self, mensaje):
                self.mensaje = mensaje

        vista = VistaFalsa()
        controller = PrincipalController(partida, vista)
        controller._procesar_accion((20, 20))

        self.assertEqual(partida.estado, "principal")
        self.assertEqual(
            vista.mensaje,
            "No es posible combatir sin puntos de vida",
        )

    def test_ingredientes_no_comestibles_no_recuperan_vida(self):
        partida = Partida()
        partida.vida = 20
        partida.inventario["harina"] = 1

        with self.assertRaisesRegex(ValueError, "no se puede consumir"):
            partida.comer_item("harina")
        self.assertEqual(partida.inventario["harina"], 1)
        self.assertEqual(partida.vida, 20)

    def test_combate_conserva_vida_y_agrega_suciedad_una_vez(self):
        partida = Partida()
        partida.mascota.enjuagar()
        controller = CombateController(partida)
        controller.player.health = 650
        controller.enemy.health = 0

        controller.actualizar_movimiento()
        self.assertEqual(partida.vida, 65)
        self.assertEqual(partida.mascota.dirtiness, 30)

        controller._registrar_abandono()
        self.assertEqual(partida.mascota.dirtiness, 30)

        controller.reiniciar_pelea()
        self.assertEqual(controller.player.health, 650)

    def test_salto_doble_supera_la_altura_de_los_cuatro_proyectiles(self):
        controller = CombateController(Partida())
        altura_inicial = controller.player.y

        controller.pressed = {pygame.K_UP}
        controller.actualizar_movimiento()
        controller.pressed.clear()
        for _ in range(17):
            controller.actualizar_movimiento()

        controller.pressed = {pygame.K_UP}
        controller.actualizar_movimiento()
        controller.pressed.clear()
        altura_maxima = controller.player.y
        for _ in range(25):
            controller.actualizar_movimiento()
            altura_maxima = min(altura_maxima, controller.player.y)

        self.assertGreaterEqual(altura_inicial - altura_maxima, 247)


if __name__ == "__main__":
    unittest.main()
