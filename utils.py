"""Funciones auxiliares: LED/GPIO, grabación de audio, STT, TTS y llamadas a Claude."""

import json
import os
import threading
import time
import wave
from datetime import datetime

import pyaudio
import speech_recognition as sr
from anthropic import Anthropic

import config


def log(*args):
    if config.DEBUG:
        print("[DEBUG]", *args)


# --------------------------------------------------------------------------
# LED
# --------------------------------------------------------------------------

class LedController:
    """Controla el LED indicador: encendido fijo, apagado o parpadeo."""

    def __init__(self, gpio):
        self._gpio = gpio
        self._blink_thread = None
        self._stop_blink = threading.Event()

    def on(self):
        self._stop_blinking()
        self._gpio.output(config.LED_PIN, self._gpio.HIGH)

    def off(self):
        self._stop_blinking()
        self._gpio.output(config.LED_PIN, self._gpio.LOW)

    def blink(self, interval=None):
        self._stop_blinking()
        self._stop_blink.clear()
        interval = interval or config.LED_BLINK_INTERVAL

        def _loop():
            state = False
            while not self._stop_blink.is_set():
                state = not state
                self._gpio.output(config.LED_PIN, self._gpio.HIGH if state else self._gpio.LOW)
                time.sleep(interval)

        self._blink_thread = threading.Thread(target=_loop, daemon=True)
        self._blink_thread.start()

    def _stop_blinking(self):
        if self._blink_thread and self._blink_thread.is_alive():
            self._stop_blink.set()
            self._blink_thread.join()
        self._blink_thread = None


# --------------------------------------------------------------------------
# Audio: grabación
# --------------------------------------------------------------------------

def record_audio_while_pressed(is_pressed_fn, output_path, max_seconds=None):
    """Graba audio del micrófono mientras is_pressed_fn() devuelva True."""
    max_seconds = max_seconds or config.MAX_RECORDING_SECONDS
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=pyaudio.paInt16,
        channels=config.AUDIO_CHANNELS,
        rate=config.AUDIO_SAMPLE_RATE,
        input=True,
        frames_per_buffer=config.AUDIO_CHUNK_SIZE,
    )

    frames = []
    start = time.time()
    log("Iniciando grabación...")
    while is_pressed_fn() and (time.time() - start) < max_seconds:
        data = stream.read(config.AUDIO_CHUNK_SIZE, exception_on_overflow=False)
        frames.append(data)

    log(f"Grabación finalizada ({time.time() - start:.1f}s)")
    stream.stop_stream()
    stream.close()
    audio.terminate()

    with wave.open(output_path, "wb") as wf:
        wf.setnchannels(config.AUDIO_CHANNELS)
        wf.setsampwidth(audio.get_sample_size(pyaudio.paInt16))
        wf.setframerate(config.AUDIO_SAMPLE_RATE)
        wf.writeframes(b"".join(frames))

    return output_path


# --------------------------------------------------------------------------
# Speech-to-Text
# --------------------------------------------------------------------------

def speech_to_text(audio_path):
    """Convierte un archivo de audio a texto usando SpeechRecognition (Google STT)."""
    recognizer = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio_data = recognizer.record(source)

    try:
        text = recognizer.recognize_google(audio_data, language=config.STT_LANGUAGE)
        log(f"Texto reconocido: {text}")
        return text
    except sr.UnknownValueError:
        log("No se pudo entender el audio")
        return None
    except sr.RequestError as e:
        log(f"Error en el servicio de reconocimiento: {e}")
        return None


# --------------------------------------------------------------------------
# Claude API
# --------------------------------------------------------------------------

def ask_claude(text, client=None, history=None):
    """Envía el texto a Claude y devuelve la respuesta en texto."""
    client = client or Anthropic(api_key=config.ANTHROPIC_API_KEY)
    messages = list(history) if history else []
    messages.append({"role": "user", "content": text})

    response = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=config.CLAUDE_MAX_TOKENS,
        system=config.CLAUDE_SYSTEM_PROMPT,
        messages=messages,
    )
    reply = "".join(block.text for block in response.content if block.type == "text")
    log(f"Respuesta de Claude: {reply}")
    return reply


# --------------------------------------------------------------------------
# Text-to-Speech
# --------------------------------------------------------------------------

def text_to_speech(text, output_path):
    """Convierte texto a audio usando gTTS o pyttsx3, según config.TTS_ENGINE."""
    if config.TTS_ENGINE == "pyttsx3":
        import pyttsx3

        engine = pyttsx3.init()
        engine.save_to_file(text, output_path)
        engine.runAndWait()
    else:
        from gtts import gTTS

        tts = gTTS(text=text, lang=config.TTS_LANGUAGE)
        tts.save(output_path)

    return output_path


def play_audio(path):
    """Reproduce un archivo de audio por el parlante."""
    if path.endswith(".wav"):
        _play_wav(path)
    else:
        os.system(f"mpg123 -q '{path}'")


def _play_wav(path):
    audio = pyaudio.PyAudio()
    with wave.open(path, "rb") as wf:
        stream = audio.open(
            format=audio.get_format_from_width(wf.getsampwidth()),
            channels=wf.getnchannels(),
            rate=wf.getframerate(),
            output=True,
        )
        data = wf.readframes(config.AUDIO_CHUNK_SIZE)
        while data:
            stream.write(data)
            data = wf.readframes(config.AUDIO_CHUNK_SIZE)
        stream.stop_stream()
        stream.close()
    audio.terminate()


# --------------------------------------------------------------------------
# Historial de conversaciones
# --------------------------------------------------------------------------

def save_conversation(user_text, assistant_text, path=None):
    """Agrega un intercambio (usuario/asistente) al archivo JSON de conversaciones."""
    path = path or config.CONVERSATIONS_FILE
    entry = {
        "timestamp": datetime.now().isoformat(),
        "user": user_text,
        "assistant": assistant_text,
    }

    history = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            try:
                history = json.load(f)
            except json.JSONDecodeError:
                history = []

    history.append(entry)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
