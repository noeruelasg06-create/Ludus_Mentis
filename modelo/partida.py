class Partida:

    def __init__(self):

        self.activa = True

        self.estado = "inicio"
        self.habitacion = "sala"

    def iniciar(self):

        self.estado = "principal"

    def descansar(self):
        print("Acción pendiente: descansar.")

    def comprar(self):
        print("Acción pendiente: comprar.")

    def comer(self):
        print("Acción pendiente: comer.")

    def cocinar(self):
        print("Acción pendiente: cocinar.")

    def duchar(self):
        print("Acción pendiente: duchar.")