import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from recursos.constantes import (
    DIALOGO_DELTA_MAXIMO,
    DIALOGO_TIEMPO_ESPERA_OLLAMA,
    OLLAMA_MODELO,
    OLLAMA_URL_CHAT,
)

INSTRUCCIONES_GENERALES = (
    "Responde en español, de forma breve y coherente con el historial. "
    "Evalúa exclusivamente el último mensaje del jugador. Al inicio no conoces "
    "al jugador ni sabes por qué está aquí o si sus intenciones son pacíficas. "
    "No des por hecho que busca negociar o combatir. Si el mensaje es ambiguo "
    "o solo un saludo, pide una aclaración concreta. No aceptes propuestas ni "
    "cambies de opinión sin evaluar razones claras y coherentes. Decide si el "
    "mensaje afecta al personaje; si no, usa afecta=false y deltas en 0. Si "
    "afecta, usa deltas enteros entre -20 y 20. Devuelve únicamente un objeto "
    "JSON válido con estas claves y tipos: "
    '{"respuesta": string, "emocion": string, "afecta": boolean, '
    '"delta_confianza": integer, "delta_miedo": integer}.'
)


class DialogoIA:
    def responder(self, personaje, estado, historial, mensaje):
        mensajes = [
            {
                "role": "system",
                "content": (
                    f"{INSTRUCCIONES_GENERALES}\n\n"
                    f"{personaje['personalidad']}\n\n"
                    f"Personalidad seleccionada: [{personaje['codigo']}]. "
                    f"Estado actual: emoción={estado['emocion']}, "
                    f"confianza={estado['confianza']}, miedo={estado['miedo']}. "
                    "Evalúa el mensaje actual y responde siguiendo exactamente el JSON indicado."
                ),
            }
        ]

        for turno in historial:
            mensajes.append({"role": "user", "content": turno["mensaje"]})
            mensajes.append(
                {
                    "role": "assistant",
                    "content": json.dumps(turno["resultado"], ensure_ascii=False),
                }
            )

        mensajes.append({"role": "user", "content": mensaje})
        solicitud = Request(
            OLLAMA_URL_CHAT,
            data=json.dumps(
                {
                    "model": OLLAMA_MODELO,
                    "messages": mensajes,
                    "stream": False,
                    "format": "json",
                },
                ensure_ascii=False,
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(
                solicitud, timeout=DIALOGO_TIEMPO_ESPERA_OLLAMA
            ) as respuesta_http:
                cuerpo = json.loads(respuesta_http.read().decode("utf-8"))
        except HTTPError as error:
            detalle = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Ollama respondió HTTP {error.code}: {detalle}"
            ) from error
        except URLError as error:
            raise RuntimeError(
                "No se pudo conectar con Ollama en localhost:11434. "
                "Comprueba que Ollama esté iniciado y que el modelo esté descargado."
            ) from error
        except TimeoutError as error:
            raise RuntimeError("Ollama tardó demasiado en responder.") from error

        try:
            resultado = json.loads(cuerpo["message"]["content"])
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise RuntimeError(
                "Ollama no devolvió una respuesta JSON válida."
            ) from error

        return self._validar_resultado(resultado)

    @staticmethod
    def _validar_resultado(resultado):
        campos = {
            "respuesta": str,
            "emocion": str,
            "afecta": bool,
            "delta_confianza": int,
            "delta_miedo": int,
        }
        if not isinstance(resultado, dict) or any(
            campo not in resultado
            or not isinstance(resultado[campo], tipo)
            or (tipo is int and isinstance(resultado[campo], bool))
            for campo, tipo in campos.items()
        ):
            raise RuntimeError(
                "El JSON de Ollama no contiene los campos y tipos esperados."
            )

        resultado["respuesta"] = resultado["respuesta"].strip()
        resultado["emocion"] = resultado["emocion"].strip()
        if not resultado["respuesta"] or not resultado["emocion"]:
            raise RuntimeError("Ollama devolvió una respuesta o emoción vacía.")

        if resultado["afecta"]:
            resultado["delta_confianza"] = max(
                -DIALOGO_DELTA_MAXIMO,
                min(DIALOGO_DELTA_MAXIMO, resultado["delta_confianza"]),
            )
            resultado["delta_miedo"] = max(
                -DIALOGO_DELTA_MAXIMO,
                min(DIALOGO_DELTA_MAXIMO, resultado["delta_miedo"]),
            )
        else:
            resultado["delta_confianza"] = 0
            resultado["delta_miedo"] = 0

        return resultado
