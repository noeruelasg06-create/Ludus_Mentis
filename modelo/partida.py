from modelo.mascota import Mascota
from recursos.constantes import CONTROLES_PREDETERMINADOS


class Partida:
    VIDA_MAXIMA = 100
    RECUPERACION_COMIDA = 10
    RECUPERACION_PAY = 60
    RECUPERACION_DESCANSO = 5
    ITEMS_CONSUMIBLES = {"manzana", "leche", "pay_manzana"}
    ITEMS = {
        "harina": "Harina",
        "huevo": "Huevo",
        "manzana": "Manzana",
        "leche": "Leche",
        "pay_manzana": "Pay de manzana",
    }
    PRECIOS_TIENDA = {
        "harina": 2,
        "huevo": 2,
        "manzana": 2,
        "leche": 2,
    }
    INGREDIENTES_PAY = ("huevo", "leche", "manzana", "harina")

    def __init__(self):

        self.activa = True

        self.estado = "inicio"
        self.habitacion = "sala"
        self.mascota = Mascota()
        self._vida = self.VIDA_MAXIMA
        self.bono_pay_pendiente = False
        self._dinero = 100
        self.inventario = {item: 0 for item in self.ITEMS}
        self.controles = CONTROLES_PREDETERMINADOS.copy()

    def iniciar(self):

        self.estado = "principal"

    @property
    def dinero(self):
        return self._dinero

    @dinero.setter
    def dinero(self, cantidad):
        self._dinero = max(0, min(999999, int(cantidad)))

    @property
    def vida(self):
        return self._vida

    @vida.setter
    def vida(self, porcentaje):
        self._vida = max(0, min(self.VIDA_MAXIMA, int(porcentaje)))

    def recuperar_vida(self, porcentaje):
        self.vida = self.vida + porcentaje

    def aplicar_efecto_consumible(self, item):
        if item not in self.ITEMS_CONSUMIBLES:
            raise ValueError("El artículo no se puede consumir.")
        if item == "pay_manzana":
            self.recuperar_vida(self.RECUPERACION_PAY)
            self.bono_pay_pendiente = True
        else:
            self.recuperar_vida(self.RECUPERACION_COMIDA)

    def comprar_item(self, item):
        if item not in self.PRECIOS_TIENDA:
            raise ValueError("El artículo no está disponible en la tienda.")

        precio = self.PRECIOS_TIENDA[item]
        if self.dinero < precio:
            return False

        self.dinero -= precio
        self.inventario[item] += 1
        return True

    def crear_pay_manzana(self):
        if any(self.inventario[item] < 1 for item in self.INGREDIENTES_PAY):
            return False

        for item in self.INGREDIENTES_PAY:
            self.inventario[item] -= 1
        self.inventario["pay_manzana"] += 1
        return True

    def comer_item(self, item):
        if item not in self.inventario:
            raise ValueError("El artículo no existe en el inventario.")
        if item not in self.ITEMS_CONSUMIBLES:
            raise ValueError("El artículo no se puede consumir.")
        if self.inventario[item] < 1:
            return False

        self.inventario[item] -= 1
        self.aplicar_efecto_consumible(item)
        return True

    def descansar(self):
        self.recuperar_vida(self.RECUPERACION_DESCANSO)
        return True
