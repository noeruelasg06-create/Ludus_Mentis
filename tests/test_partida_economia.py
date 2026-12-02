import unittest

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
        partida.inventario["pay_manzana"] = 1

        self.assertTrue(partida.comer_item("pay_manzana"))
        self.assertEqual(partida.inventario["pay_manzana"], 0)
        self.assertFalse(partida.comer_item("pay_manzana"))


if __name__ == "__main__":
    unittest.main()
