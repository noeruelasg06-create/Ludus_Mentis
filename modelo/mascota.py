class Mascota:
    POSICIONES_MANCHAS = (
        (0.43, 0.30),
        (0.58, 0.42),
        (0.38, 0.51),
        (0.64, 0.62),
        (0.48, 0.75),
    )

    def __init__(self, suciedad=100):
        self._suciedad = 0
        self.manchas = []
        self.burbujas = []
        self.ensuciar(suciedad)

    @property
    def dirtiness(self):
        return self._suciedad

    @property
    def cantidad_manchas(self):
        if self._suciedad == 0:
            return 0
        return min(5, self._suciedad // 20 + 1)

    def ensuciar(self, cantidad=100):
        cantidad = max(0, int(cantidad))
        if cantidad == 0:
            return

        self._suciedad = min(100, self._suciedad + cantidad)
        self.manchas = list(self.POSICIONES_MANCHAS[:self.cantidad_manchas])
        self.burbujas.clear()

    def limpiar_mancha(self, posicion):
        if posicion not in self.manchas:
            return False

        self.manchas.remove(posicion)
        self.burbujas.append(posicion)
        cantidad_restante = len(self.manchas)
        limite_suciedad = max(0, cantidad_restante * 20 - 1)
        self._suciedad = min(self._suciedad - 1, limite_suciedad)
        return True

    def enjuagar(self):
        self._suciedad = 0
        self.manchas.clear()
        self.burbujas.clear()
