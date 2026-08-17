# Alexa2.0 🎙️

Asistente de voz inteligente para Raspberry Pi 3B, impulsado por la API de Claude (Anthropic). Presiona un botón, habla, y recibe una respuesta hablada generada por IA.

## Hardware necesario

- Raspberry Pi 3B (o superior)
- Micrófono USB
- Parlante USB o salida por jack 3.5mm
- Botón push conectado a GPIO 17
- LED indicador conectado a GPIO 27 (opcional)

## Funcionamiento (push-to-talk)

1. El usuario mantiene presionado el botón para hablar.
2. Mientras el botón está presionado, se graba audio desde el micrófono. El LED se enciende para indicar que se está grabando.
3. Al soltar el botón, el audio grabado se convierte a texto (speech-to-text). El LED parpadea indicando que se está procesando.
4. El texto se envía a la API de Claude.
5. Se recibe la respuesta de Claude en texto.
6. La respuesta se convierte a audio (text-to-speech).
7. El audio se reproduce por el parlante. El LED indica que se está respondiendo y luego se apaga al finalizar.

## Stack técnico

- **Lenguaje:** Python 3
- **IA:** Claude API (Anthropic Python SDK)
- **Speech-to-Text:** SpeechRecognition (o Google Cloud Speech-to-Text)
- **Text-to-Speech:** pyttsx3 o gTTS
- **GPIO:** RPi.GPIO (control de botón y LED)
- **Audio:** pyaudio

## Estructura del proyecto

```
alexa-raspberry/
├── main.py            # Lógica principal (loop, GPIO, orquestación)
├── config.py           # Configuración y variables (API keys, GPIO pins, etc.)
├── utils.py            # Funciones auxiliares (audio, STT, TTS, Claude API)
├── requirements.txt     # Dependencias del proyecto
└── README.md            # Este archivo
```

## Features opcionales

- Guardado de historial de conversaciones en un archivo JSON local
- Configuración de tiempo máximo de grabación
- Modo debug con logs detallados
- Manejo de errores y reintentos ante fallos de red o de la API
- Recarga en caliente (hot-reload) sin reiniciar el proceso

## Instalación

```bash
git clone <repo-url>
cd alexa-raspberry
pip install -r requirements.txt
```

Configura tu API key de Claude y los pines GPIO en `config.py` (o mediante variables de entorno).

## Uso

```bash
python3 main.py
```

Mantén presionado el botón, habla tu consulta, suelta el botón y espera la respuesta hablada del asistente.

## Roadmap

- [ ] Implementación de `main.py` con el loop principal y manejo de GPIO
- [ ] Implementación de `config.py`
- [ ] Implementación de `utils.py` (audio, STT, TTS, integración con Claude API)
- [ ] `requirements.txt` con las dependencias
