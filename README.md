# Ludus Mentis

**Ludus Mentis** es un videojuego de escritorio desarrollado en Python que combina aventura, cuidado de una mascota, combate en 2D y conversaciones con personajes controlados por inteligencia artificial. El jugador explora distintas habitaciones, administra recursos y se relaciona con adversarios cuyas reacciones dependen de la conversación.

El proyecto integra programación orientada a objetos, una arquitectura organizada en modelo-vista-controlador (MVC), persistencia relacional con SQLite y comunicación local con un modelo de lenguaje mediante Ollama.

## Objetivo del proyecto

Desarrollar una experiencia interactiva que reúna varios sistemas de juego en una aplicación de escritorio:

- Explorar la sala, la cocina, el baño y la habitación.
- Cuidar a la mascota mediante actividades de limpieza.
- Comprar artículos, administrar el inventario y preparar recetas.
- Conversar con adversarios con personalidades y estados emocionales propios.
- Desbloquear combates a partir de las interacciones y combatir con controles configurables.
- Consultar información de la partida y su actividad en SQLite desde el juego.

## Funcionalidades principales

### Exploración y cuidado

La partida se desarrolla en varias habitaciones con fondos y actividades propios. En el baño se puede limpiar a la mascota; en la sala se accede a la tienda y en la cocina se preparan alimentos, como el pay de manzana, con los ingredientes disponibles.

### Diálogo con inteligencia artificial

El juego envía los mensajes al servicio local Ollama. El modelo responde en español y devuelve información estructurada en JSON; el juego valida esa respuesta y actualiza, cuando corresponde, la confianza, el miedo y la emoción del personaje. Las personalidades y los estados de conversación se almacenan en SQLite.

### Combate

El sistema de combate incluye movimiento, salto doble, ataques, defensa y distintos niveles de dificultad. Cada victoria concede 25 monedas y queda registrada en la base de datos.

### Persistencia y consultas

SQLite conserva información asociada a la partida, como la habitación actual, el dinero, el inventario, las teclas asignadas y los registros de conversaciones y combates. La pantalla de consultas permite revisar la información del juego; algunas secciones son de solo lectura para proteger los datos.

La persistencia cubre los datos indicados, pero no equivale a guardar y restaurar cada aspecto temporal de la partida.

## Arquitectura

El código está dividido por responsabilidad:

| Directorio o archivo | Responsabilidad |
| --- | --- |
| `main.py` | Inicializa Pygame, conecta los componentes y ejecuta el ciclo principal del juego. |
| `modelo/` | Estado de la partida, entidades del juego y acceso a SQLite. |
| `vista/` | Interfaz, pantallas y representación visual. |
| `controlador/` | Entrada del usuario y coordinación de la lógica de cada pantalla. |
| `recursos/` | Constantes, recursos multimedia, utilidades e integración con Ollama. |
| `base_datos/schema.sql` | Esquema, relaciones, restricciones, vistas y datos iniciales de SQLite. |
| `assets/` | Sprites, fondos, objetos, música y efectos de sonido. |
| `tests/` | Pruebas automatizadas de mascota, economía y persistencia. |

### Diagrama del modelo de datos

[Consultar el diagrama UML/relacional de la base de datos](https://drawsql.app/teams/ruelas/diagrams/lutus-mentis).

## Requisitos

- Python 3.12 recomendado.
- Pygame para ejecutar la aplicación.
- Ollama y el modelo `qwen2.5:7b-instruct` para utilizar las conversaciones con IA.

SQLite y las bibliotecas HTTP/JSON utilizadas por el juego forman parte de la biblioteca estándar de Python. Ollama debe estar disponible en `http://localhost:11434`; no se requiere una clave de API externa.

## Instalación y ejecución

Desde la carpeta del proyecto, crea y activa un entorno virtual. En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

En Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instala Pygame:

```bash
python -m pip install pygame
```

Para habilitar los diálogos con IA, instala Ollama y asegúrate de que el servicio esté en ejecución. Si no se inicia automáticamente, ejecuta `ollama serve` en una terminal aparte. Después descarga el modelo configurado:

```bash
ollama pull qwen2.5:7b-instruct
```

Con el servicio Ollama en ejecución, inicia el juego desde la raíz del proyecto:

```bash
python main.py
```

> Sin Ollama disponible, las funciones que solicitan respuestas de IA no podrán completar la conversación. La exploración, el combate y los demás sistemas locales no requieren una conexión a un servicio externo.

## Controles predeterminados

Los controles se pueden reasignar desde **Ajustes → Cambiar teclas**.

| Acción | Tecla |
| --- | --- |
| Moverse | Flechas o `A` / `D` |
| Saltar | Flecha arriba o `C` |
| Ataque fuerte | `R` |
| Ataque especial | `W` |
| Bloquear | `P` |

