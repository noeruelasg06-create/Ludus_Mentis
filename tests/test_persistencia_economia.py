import os
import unittest
from unittest.mock import patch

import pygame

from controlador.principal_controller import PrincipalController
from modelo.partida import Partida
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
        self.persistencia.comprar_articulo("manzana")
        self.persistencia.comprar_articulo("leche")
        self.assertTrue(self.persistencia.consumir_articulo("manzana")[0])
        self.assertTrue(self.persistencia.consumir_articulo("leche")[0])
        with self.assertRaisesRegex(ValueError, "no se puede consumir"):
            self.persistencia.consumir_articulo("harina")
        self.assertEqual(
            len(self.persistencia.consultar_tabla("economia")),
            10,
        )
        with self.assertRaises(ValueError):
            self.persistencia.comprar_articulo("pay_manzana")

    def test_consumir_comida_persistida_recupera_vida(self):
        partida = Partida()
        partida.vida = 25
        self.persistencia.comprar_articulo("manzana")
        partida.inventario.update(self.persistencia.cargar_economia()["inventario"])

        class VistaFalsa:
            mensaje_modal = ""

            def accion_modal_en(self, posicion):
                return "comer", "manzana"

        controlador = PrincipalController(
            partida,
            VistaFalsa(),
            persistencia=self.persistencia,
        )
        controlador._procesar_evento_modal((0, 0))

        self.assertEqual(partida.vida, 35)
        self.assertEqual(partida.inventario["manzana"], 0)

    def test_consumir_pay_persistido_activa_bono_para_siguiente_combate(self):
        partida = Partida()
        partida.vida = 0
        for item in ("harina", "huevo", "manzana", "leche"):
            self.persistencia.comprar_articulo(item)
        creado, economia = self.persistencia.cocinar_receta("pay_manzana")
        self.assertTrue(creado)
        partida.inventario.update(economia["inventario"])

        class VistaFalsa:
            mensaje_modal = ""

            def accion_modal_en(self, posicion):
                return "comer", "pay_manzana"

        controlador = PrincipalController(
            partida,
            VistaFalsa(),
            persistencia=self.persistencia,
        )
        controlador._procesar_evento_modal((0, 0))

        self.assertEqual(partida.vida, 60)
        self.assertEqual(partida.inventario["pay_manzana"], 0)
        self.assertTrue(partida.bono_pay_pendiente)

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
