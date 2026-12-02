# Ludus_Mentis

## Configuración inicial

### 1. Configurar SSH con GitHub

Si todavía no tienes una clave SSH, créala:

```bash
ssh-keygen -t ed25519 -C "tu-correo-de-GitHub"
```

Pulsa **Enter** para aceptar la ubicación sugerida. Si ya existe una clave y no quieres reemplazarla, no confirmes la sobrescritura.

Inicia el agente SSH, agrega la clave y muestra la clave pública:

```bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
```

Copia la clave pública y agrégala en GitHub en **Settings → SSH and GPG keys → New SSH key**. Comparte únicamente la clave `.pub`; nunca compartas la clave privada `id_ed25519`.

Prueba la conexión:

```bash
ssh -T git@github.com
```

### 2. Configurar Git

Usa tu nombre y el correo asociado con GitHub:

```bash
git config --global user.name "Tu nombre"
git config --global user.email "tu-correo-de-GitHub"
```

### 3. Clonar directamente la rama `beta`

Ve a la carpeta donde quieras guardar el proyecto y clona la rama `beta`:

```bash
mkdir 
cd 
git clone --branch beta --single-branch git@github.com:noeruelasg06-create/Ludus_Mentis.git
cd Ludus_Mentis
git status
```

### 4. Instalar Pygame

Activa el entorno de Python que usarás para el proyecto y luego instala Pygame:

```bash
python -m pip install pygame
```

En Linux, si el comando `python` no existe, usa:

```bash
python3 -m pip install pygame
```

Comprueba que se instaló correctamente:

```bash
python -c "import pygame; print(pygame.version.ver)"
```

### 5. Configurar Ollama para el diálogo

Instala Ollama desde [ollama.com](https://ollama.com/), inicia el servicio y
descarga el modelo configurado para el juego:

```bash
ollama pull qwen2.5:7b-instruct
```

El juego envía los mensajes a `http://localhost:11434` y recibe respuestas
JSON para la contestación, emoción y cambios de confianza/miedo. La personalidad
de cada adversario se guarda en la tabla `enemigos` de SQLite. El modelo y la
dirección del servicio se configuran en `recursos/constantes.py`.

## Base de datos SQLite

Al iniciar, el juego crea o reutiliza la partida activa en
`base_datos/ludus_mentis.db`. El esquema está en
[`base_datos/schema.sql`](./base_datos/schema.sql) y define ocho tablas:
jugadores, habitaciones, enemigos, partidas, estado por enemigo, conversaciones,
mensajes y combates. Se usa el módulo `sqlite3` incluido con Python; no requiere
servidor ni paquetes adicionales.

Se conservan por enemigo y partida la confianza, el miedo, la emoción y los
historiales de conversación. Los nombres, saludos y personalidades de los
enemigos también se obtienen de SQLite, incluidos sus contextos para Ollama;
no se mantienen copias en archivos de recursos. También se guardan la
dificultad y el resultado de cada combate y la habitación actual. Al cerrar el
juego, la partida queda marcada como terminada. Para elegir otra ubicación,
define `LUDUS_SQLITE_PATH`;
las rutas relativas se resuelven desde la raíz del proyecto. El archivo
`.env.example` muestra la variable, pero Python no carga archivos `.env`
automáticamente.

## Audio

La música está en `assets/audio/musica/`: `inicio.ogg` acompaña la intro,
`principal_fondo.wav` el menú, las habitaciones y el diálogo, y `lucha.wav`
el combate. Los efectos WAV se guardan en `assets/audio/efectos/`: botones,
cancelar, iniciar, ataque, fuego y cristal (lanzamiento e impacto), salto,
bloqueo, victoria y derrota. En combate, **A/D** y las flechas mueven al jugador
y orientan su mirada según la dirección del movimiento. Los
MP3 originales se conservan junto a los WAV convertidos. En **Ajustes**, usa
**- / +** para
reducir o aumentar el volumen en pasos de 10%; el control afecta música y
efectos.

El combate comienza en dificultad **normal**. Puedes cambiarla en cualquier
momento con las teclas **1-4**. Los sonidos de ataque, salto, bloqueo, pausa y
reanudación usan los WAV existentes en `assets/audio/efectos/`; los sonidos de
ataque y bloqueo se reproducen al iniciar su acción, sin reiniciarse durante la
misma animación.
Si la entidad está contra un borde y recibe tres golpes, se teletransporta.
Mantener la presión contra ella en el borde durante un segundo activa su orbe
repulsora.

## Subir cambios a `beta`

Después de editar archivos, ejecuta:

```bash
git add .
git commit -m "Describe brevemente tus cambios"
git push origin beta
```

Si `git status` indica que no hay cambios, no hace falta crear un commit. Antes de empezar a trabajar en una copia que ya existe, actualízala con:

```bash
git pull origin beta
```

## Limpieza de la mascota

En la pantalla principal, arrastra el jabón desde el lateral izquierdo sobre las manchas para aplicar espuma. Después, arrastra la ducha sobre la mascota para enjuagarla. La suciedad inicia en 100 en una partida nueva y no se muestra como indicador. El estado se conserva al cambiar de habitación durante la sesión; el proyecto todavía no cuenta con guardado de partidas.

El lavado solo está disponible en Baño. En Sala, **Comprar** abre la tienda; en Cocina, **Cocinar** permite crear un pay de manzana con harina, huevo, leche y manzana, y **Comer** muestra los alimentos disponibles. El dinero y las cantidades del inventario se conservan durante la partida actual.
