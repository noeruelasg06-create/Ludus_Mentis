import os
import unittest
from unittest.mock import patch

import pygame

from modelo.sqlite_repository import SQLiteRepository
from recursos.constantes import CONTROLES_PREDETERMINADOS


class PersistenciaEconomiaTests(unittest.TestCase):
    def setUp(self):
        self.entorno = patch.dict(os.environ, {"LUDUS_SQLITE_PATH": ":memory:"})
        self.entorno.start()
        self.persistencia = SQLiteRepository.desde_entorno()

    def tearDown(self):
        self.persistencia.cerrar()
        self.entorno.stop()

    def test_inicializa_tienda_inventario_y_controles_relacionados(self):
        economia = self.persistencia.cargar_economia()

        self.assertEqual(economia["dinero"], 100)
        self.assertEqual(economia["inventario"]["harina"], 0)
        self.assertEqual(self.persistencia.cargar_controles(), CONTROLES_PREDETERMINADOS)
        self.assertIn(
            "tienda",
            {tabla["nombre"] for tabla in self.persistencia.listar_tablas_consulta()},
        )
        self.assertEqual(
            len(self.persistencia.consultar_tabla("tienda")),
            5,
        )
        self.assertEqual(
            len(self.persistencia.consultar_tabla("inventario")),
            5,
        )
        self.assertEqual(self.persistencia.consultar_tabla("economia"), [])
        self.assertTrue(self.persistencia.consultar_tabla("recetas"))
        self.assertTrue(self.persistencia.consultar_tabla("controles"))

    def test_compra_cocina_y_consumo_actualizan_saldo_e_inventario(self):
        for articulo in ("harina", "huevo", "manzana", "leche"):
            self.persistencia.comprar_articulo(articulo)

        creada, economia = self.persistencia.cocinar_receta("pay_manzana")
        self.assertTrue(creada)
        self.assertEqual(economia["dinero"], 92)
        self.assertEqual(economia["inventario"]["pay_manzana"], 1)
        self.assertEqual(economia["inventario"]["harina"], 0)

        consumida, economia = self.persistencia.consumir_articulo("pay_manzana")
        self.assertTrue(consumida)
        self.assertEqual(economia["inventario"]["pay_manzana"], 0)
        self.assertEqual(
            len(self.persistencia.consultar_tabla("economia")),
            6,
        )
        with self.assertRaises(ValueError):
            self.persistencia.comprar_articulo("pay_manzana")

    def test_compra_sin_saldo_no_modifica_datos(self):
        self.persistencia.conexion.execute(
            "UPDATE economia_partida SET dinero = 0 WHERE partida_id = ?",
            (self.persistencia.partida_id,),
        )
        self.persistencia.conexion.commit()

        with self.assertRaisesRegex(ValueError, "suficiente dinero"):
            self.persistencia.comprar_articulo("harina")

        economia = self.persistencia.cargar_economia()
        self.assertEqual(economia["dinero"], 0)
        self.assertEqual(economia["inventario"]["harina"], 0)
        self.assertEqual(self.persistencia.consultar_tabla("economia"), [])

    def test_victoria_otorga_recompensa_una_sola_vez_y_la_relaciona(self):
        self.persistencia.iniciar_combate("centinela_alfa", "normal")

        recompensa = self.persistencia.finalizar_combate("victoria", 700, 0)
        repetida = self.persistencia.finalizar_combate("victoria", 700, 0)

        self.assertEqual(recompensa, 25)
        self.assertEqual(repetida, 0)
        self.assertEqual(self.persistencia.cargar_economia()["dinero"], 125)
        movimientos = self.persistencia.consultar_tabla("economia")
        self.assertEqual(len(movimientos), 1)
        self.assertIn("Victoria en combate", movimientos[0]["detalle"])
        self.assertIsNotNone(movimientos[0]["combate_id"])
        self.assertEqual(movimientos[0]["cambio_dinero"], 25)

    def test_reasignacion_de_teclas_valida_duplicados_y_teclas_reservadas(self):
        controles = self.persistencia.guardar_control(
            "ataque_ligero",
            pygame.K_f,
        )
        self.assertEqual(controles["ataque_ligero"], pygame.K_f)

        with self.assertRaisesRegex(ValueError, "ya está asignada"):
            self.persistencia.guardar_control("parry", pygame.K_f)
        with self.assertRaisesRegex(ValueError, "reservadas"):
            self.persistencia.guardar_control("parry", pygame.K_ESCAPE)

        self.assertEqual(
            self.persistencia.restablecer_controles(),
            CONTROLES_PREDETERMINADOS,
        )


if __name__ == "__main__":
    unittest.main()
