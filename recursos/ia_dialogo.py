import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from recursos.constantes import (
    DIALOGO_DELTA_MAXIMO,
    DIALOGO_TIEMPO_ESPERA_OLLAMA,
    OLLAMA_MODELO,
    OLLAMA_URL_CHAT,
)


class DialogoIA:
    def __init__(self):
        contenido = (
            Path(__file__).resolve().parent / "personalidades.txt"
        ).read_text(encoding="utf-8")
        self.instrucciones, self.personalidades = self._cargar_contexto(contenido)

    def responder(self, personaje_id, estado, historial, mensaje):
        if personaje_id not in self.personalidades:
            raise ValueError(f"No existe contexto para el personaje '{personaje_id}'.")

        mensajes = [
            {
                "role": "system",
                "content": (
                    f"{self.instrucciones}\n\n"
                    f"{self.personalidades[personaje_id]}\n\n"
                    f"Personalidad seleccionada: [{personaje_id}]. "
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
    def _cargar_contexto(contenido):
        instrucciones = []
        personalidades = {}
        personaje_actual = None

        for linea in contenido.splitlines():
            encabezado = linea.strip()
            if encabezado.startswith("[") and encabezado.endswith("]"):
                personaje_actual = encabezado[1:-1]
                personalidades[personaje_actual] = []
            elif personaje_actual is None:
                instrucciones.append(linea)
            else:
                personalidades[personaje_actual].append(linea)

        return (
            "\n".join(instrucciones).strip(),
            {
                personaje: "\n".join(lineas).strip()
                for personaje, lineas in personalidades.items()
            },
        )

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
