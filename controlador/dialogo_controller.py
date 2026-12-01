import pygame
import random


class DialogoController:

    def __init__(self, partida):
        self.partida = partida
        self.reiniciar()

    def reiniciar(self):
        self.partida.dialogo_fase = "selector"
        self.partida.dialogo_enemigo = ""
        self.partida.dialogo_personalidad = ""
        self.partida.dialogo_emocion = "Neutral"
        self.partida.dialogo_confianza = 15
        self.partida.dialogo_miedo = 10
        self.partida.dialogo_turnos = 0
        self.partida.dialogo_max_turnos = 4
        
        self.partida.dialogo_texto_ia = ""
        self.partida.dialogo_letras = 0
        self.partida.dialogo_input = ""
        self.partida.dialogo_pensando = False
        self.partida.dialogo_tiempo_pensando = 0
        self.partida.dialogo_resultado = ""
        self.partida.dialogo_carga = 0
        
        self.partida.dialogo_historial_jugador = []
        self.partida.dialogo_respuestas_usadas = []

    def procesar_eventos(self, eventos):
        for evento in eventos:
            if evento.type == pygame.QUIT:
                self.partida.activa = False

            elif evento.type == pygame.KEYDOWN:
                # FASE 1: Selector de rival
                if self.partida.dialogo_fase == "selector":
                    if evento.key == pygame.K_1:
                        self.preparar_instrucciones("Centinela Alfa", "Analítico y desconfiado")
                    elif evento.key == pygame.K_2:
                        self.preparar_instrucciones("Espectro Mental", "Arrogante pero temeroso al caos")

                # FASE 2: Ventana de objetivo antes de iniciar la charla
                elif self.partida.dialogo_fase == "instrucciones":
                    if evento.key == pygame.K_SPACE:
                        self.iniciar_chat()

                # FASE 3: Chat interactivo
                elif self.partida.dialogo_fase == "chat" and not self.partida.dialogo_pensando:
                    if evento.key == pygame.K_RETURN:
                        if len(self.partida.dialogo_input.strip()) > 0:
                            self.iniciar_pensamiento_ia(self.partida.dialogo_input)
                    elif evento.key == pygame.K_BACKSPACE:
                        self.partida.dialogo_input = self.partida.dialogo_input[:-1]
                    elif evento.key == pygame.K_TAB:
                        self.preparar_transicion("combate")
                    else:
                        if len(self.partida.dialogo_input) < 55 and evento.unicode.isprintable():
                            self.partida.dialogo_input += evento.unicode

                # FASE 4: Conclusión
                elif self.partida.dialogo_fase == "conclusion":
                    if evento.key == pygame.K_SPACE:
                        self.partida.dialogo_fase = "cargando"

    def preparar_instrucciones(self, enemigo, personalidad):
        self.partida.dialogo_enemigo = enemigo
        self.partida.dialogo_personalidad = personalidad
        self.partida.dialogo_fase = "instrucciones"

    def iniciar_chat(self):
        enemigo = self.partida.dialogo_enemigo
        self.partida.dialogo_emocion = "Cauteloso"
        self.partida.dialogo_confianza = 15
        self.partida.dialogo_miedo = 10
        self.partida.dialogo_turnos = 0
        self.partida.dialogo_fase = "chat"
        self.partida.dialogo_historial_jugador = []
        self.partida.dialogo_respuestas_usadas = []
        
        self.partida.dialogo_texto_ia = f"[{enemigo}]: Saludos. Mis sensores indican que buscas un duelo. ¿Qué propones?"
        self.partida.dialogo_letras = 0
        self.partida.dialogo_input = ""

    def iniciar_pensamiento_ia(self, mensaje_jugador):
        self.partida.dialogo_ultimo_msg = mensaje_jugador
        self.partida.dialogo_input = ""
        self.partida.dialogo_pensando = True
        self.partida.dialogo_tiempo_pensando = 40

    def elegir_frase_unica(self, opciones):
        disponibles = [f for f in opciones if f not in self.partida.dialogo_respuestas_usadas]
        if not disponibles:
            disponibles = opciones
        elegida = random.choice(disponibles)
        self.partida.dialogo_respuestas_usadas.append(elegida)
        return elegida

    def procesar_respuesta_simulada(self):
        texto = self.partida.dialogo_ultimo_msg.strip().lower()
        palabras = texto.split()
        delta_confianza = 0
        delta_miedo = 0

        # 1. Revisar memoria: ¿El jugador repite exactamente lo mismo?
        if texto in self.partida.dialogo_historial_jugador:
            delta_confianza = -10
            delta_miedo = 0
            self.partida.dialogo_emocion = "Impaciente"
            respuesta = self.elegir_frase_unica([
                "Ya dijiste eso hace un momento. Necesito argumentos nuevos, no repeticiones.",
                "Mi memoria registra que te estás repitiendo. ¿No tienes otra estrategia?",
                "Insistir con lo mismo no cambiará mis parámetros. Dame algo distinto."
            ])

        # 2. Rechazo al combate / Negativa
        elif any(p in texto for p in ["no quiero", "evitar", "sin pelear", "rechazo", "no deseo", "negociar"]):
            delta_confianza = 15
            delta_miedo = 5
            self.partida.dialogo_emocion = "Reflexivo"
            respuesta = self.elegir_frase_unica([
                "Interesante... Rechazas el conflicto directo. Convénceme de que podemos resolver esto sin pelear.",
                "Evitar el duelo requiere astucia. Dame una buena razón para desactivar mis protocolos de combate.",
                "¿Prefieres la vía pacífica? Si logras persuadirme por completo, te dejaré pasar."
            ])

        # 3. Afirmación / Disposición
        elif any(p in palabras for p in ["si", "sí", "claro", "vamos", "listo", "dale", "acepto"]):
            delta_confianza = 15
            delta_miedo = 0
            self.partida.dialogo_emocion = "Receptivo"
            respuesta = self.elegir_frase_unica([
                "Me agrada esa seguridad. Pero dime, ¿cómo planeas superar mi defensa?",
                "Bien, veo que tienes determinación. ¿Prefieres un acuerdo o medir fuerzas?",
                "Acepto tu disposición. Demuéstrame que tu mente está a la altura del reto."
            ])

        # 4. Empatía / Diplomacia
        elif any(p in texto for p in ["hola", "paz", "aliado", "entiendo", "ayuda", "razon", "razón", "hablemos", "amigo"]):
            delta_confianza = 15
            delta_miedo = 0
            self.partida.dialogo_emocion = "Comprensivo"
            respuesta = self.elegir_frase_unica([
                "Tus palabras tienen lógica. Empiezo a ver que no eres una amenaza hostil.",
                "Rara vez encuentro alguien que prefiera razonar antes de atacar. Te escucho.",
                "Tu postura diplomática está reduciendo mis protocolos de defensa."
            ])

        # 5. Intimidación / Estrategia
        elif any(p in texto for p in ["perder", "debil", "débil", "destruir", "miedo", "poder", "superior", "error", "rendirte"]):
            delta_confianza = -5
            delta_miedo = 15
            self.partida.dialogo_emocion = "Intimidado"
            respuesta = self.elegir_frase_unica([
                "Esa seguridad en tu análisis... ¿acaso ya calculaste mi punto débil?",
                "Mis simulaciones no habían previsto tanta confianza en ti. Interesante...",
                "Detecto una anomalía en tu favor. Tu estrategia empieza a presionarme."
            ])

        # 6. Respuesta abierta / Neutral
        else:
            delta_confianza = 10
            delta_miedo = 5
            self.partida.dialogo_emocion = "Analizando"
            respuesta = self.elegir_frase_unica([
                "Interesante perspectiva. ¿Qué más puedes aportar antes de tomar una decisión?",
                "Proceso tu argumento... Sigue hablando, aún estoy evaluando tus intenciones.",
                "Un punto válido, aunque todavía no es suficiente para convencerme del todo."
            ])

        self.partida.dialogo_historial_jugador.append(texto)

        self.partida.dialogo_confianza = max(0, min(100, self.partida.dialogo_confianza + delta_confianza))
        self.partida.dialogo_miedo = max(0, min(100, self.partida.dialogo_miedo + delta_miedo))
        self.partida.dialogo_turnos += 1

        self.partida.dialogo_texto_ia = f"[{self.partida.dialogo_enemigo}]: {respuesta}"
        self.partida.dialogo_letras = 0
        self.partida.dialogo_pensando = False

        suma_emocional = self.partida.dialogo_confianza + self.partida.dialogo_miedo
        if suma_emocional >= 100:
            self.preparar_transicion("victoria")
        elif self.partida.dialogo_turnos >= self.partida.dialogo_max_turnos:
            self.preparar_transicion("combate")

    def preparar_transicion(self, resultado):
        self.partida.dialogo_resultado = resultado
        self.partida.dialogo_