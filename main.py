"""Asistente de voz push-to-talk para Raspberry Pi usando la API de Claude.

Loop principal:
  1. Espera a que se presione el botón (GPIO 17).
  2. Mientras esté presionado, graba audio y enciende el LED.
  3. Al soltar, convierte el audio a texto (LED parpadea = procesando).
  4. Envía el texto a Claude y espera la respuesta (LED parpadea = respondiendo).
  5. Convierte la respuesta a audio y la reproduce. LED se apaga al terminar.
"""

import os
import tempfile
import time

import RPi.GPIO as GPIO
from anthropic import Anthropic

import config
import utils
from utils import log

MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2


def setup_gpio():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(config.BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(config.LED_PIN, GPIO.OUT)
    GPIO.output(config.LED_PIN, GPIO.LOW)


def button_is_pressed():
    return GPIO.input(config.BUTTON_PIN) == GPIO.LOW


def with_retries(fn, *args, **kwargs):
    """Ejecuta fn con reintentos ante fallos, con backoff simple."""
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            log(f"Intento {attempt}/{MAX_RETRIES} falló: {exc}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS)
    raise last_error


def handle_interaction(led, claude_client):
    with tempfile.TemporaryDirectory() as tmpdir:
        recording_path = os.path.join(tmpdir, "input.wav")
        reply_path = os.path.join(tmpdir, "reply.mp3")

        # 1. Grabar mientras el botón esté presionado
        led.on()
        utils.record_audio_while_pressed(button_is_pressed, recording_path)
        led.off()

        # 2. Speech-to-text
        led.blink()
        text = with_retries(utils.speech_to_text, recording_path)
        if not text:
            print("No se entendió el audio, intenta de nuevo.")
            led.off()
            return

        print(f"Tú: {text}")

        # 3. Enviar a Claude
        try:
            reply = with_retries(utils.ask_claude, text, claude_client)
        except Exception as exc:  # noqa: BLE001
            print(f"Error al consultar Claude: {exc}")
            led.off()
            return

        print(f"Asistente: {reply}")

        # 4. Text-to-speech y reproducción
        led.blink()
        with_retries(utils.text_to_speech, reply, reply_path)
        utils.play_audio(reply_path)
        led.off()

        # 5. Guardar conversación
        if config.SAVE_CONVERSATIONS:
            utils.save_conversation(text, reply)


def main():
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError("Falta configurar ANTHROPIC_API_KEY (variable de entorno).")

    setup_gpio()
    led = utils.LedController(GPIO)
    claude_client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

    print("Asistente listo. Mantén presionado el botón para hablar (Ctrl+C para salir).")

    try:
        while True:
            if button_is_pressed():
                handle_interaction(led, claude_client)
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\nSaliendo...")
    finally:
        led.off()
        GPIO.cleanup()


if __name__ == "__main__":
    main()
