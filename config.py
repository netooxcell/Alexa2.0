"""Configuración del asistente de voz: API keys, pines GPIO y parámetros de audio."""

import os

# --- Claude API ---
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-5")
CLAUDE_MAX_TOKENS = 1024
CLAUDE_SYSTEM_PROMPT = (
    "Eres un asistente de voz. Responde de forma breve, clara y natural, "
    "como en una conversación hablada."
)

# --- GPIO ---
BUTTON_PIN = 17
LED_PIN = 27

# --- Audio ---
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1
AUDIO_CHUNK_SIZE = 1024
MAX_RECORDING_SECONDS = 15

# --- Speech-to-Text ---
STT_LANGUAGE = "es-ES"

# --- Text-to-Speech ---
TTS_ENGINE = os.environ.get("TTS_ENGINE", "gtts")  # "gtts" o "pyttsx3"
TTS_LANGUAGE = "es"

# --- Conversación ---
SAVE_CONVERSATIONS = True
CONVERSATIONS_FILE = "conversations.json"

# --- Debug ---
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

# --- LED (parpadeo durante procesamiento/respuesta) ---
LED_BLINK_INTERVAL = 0.3
