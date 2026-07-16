"""Konfiguration: config.json laden/validieren, API-Key aus .env lesen."""

import json
import logging
import os
from pathlib import Path

from dotenv import dotenv_values

log = logging.getLogger(__name__)

PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_DIR / "config.json"
ENV_PATH = PROJECT_DIR / ".env"
# Optionaler Fallback: zentrale Secrets-.env zwei Ebenen ueber dem Projekt.
# Existiert die Datei nicht, wird sie stillschweigend ignoriert.
SECRETS_ENV_PATH = PROJECT_DIR.parent.parent / "_secrets" / ".env"
LAST_RECORDING_PATH = PROJECT_DIR / "last_recording.wav"
LOG_PATH = PROJECT_DIR / "flowdictate.log"

API_KEY_MISSING_MSG = (
    "OPENAI_API_KEY fehlt oder ist noch der Platzhalter — bitte in .env eintragen."
)
_PLACEHOLDER_MARKERS = ("DEIN-KEY", "YOUR-KEY", "PLACEHOLDER")

DEFAULTS = {
    "hotkey": "ctrl+alt+u",
    "language": "auto",
    "transcription_model": "gpt-4o-mini-transcribe",
    "cleanup_enabled": True,
    "cleanup_model": "gpt-4o-mini",
    "cleanup_max_tokens": 4000,
    "max_recording_seconds": 300,
    "sample_rate": 16000,
    "paste_restore_delay_ms": 300,
    "sounds_enabled": True,
    "overlay_enabled": True,
    "vocabulary_hint": "",
}

_ENUMS = {
    "language": ("auto", "de", "en"),
    "transcription_model": ("gpt-4o-mini-transcribe", "whisper-1"),
}
_INT_RANGES = {
    "cleanup_max_tokens": (100, 16000),
    "max_recording_seconds": (5, 1800),
    "sample_rate": (8000, 48000),
    "paste_restore_delay_ms": (50, 2000),
}


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if not CONFIG_PATH.exists():
        save_config(cfg)
        return cfg
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("config.json unlesbar (%s) — Defaults werden genutzt", exc)
        return cfg
    if not isinstance(raw, dict):
        log.warning("config.json hat kein Objekt als Wurzel — Defaults werden genutzt")
        return cfg
    for key, value in raw.items():
        if key not in DEFAULTS:
            log.warning("Unbekannter Config-Schlüssel %r wird ignoriert", key)
            continue
        cfg[key] = _validated(key, value)
    return cfg


def _validated(key: str, value):
    default = DEFAULTS[key]
    if key in _ENUMS:
        if value in _ENUMS[key]:
            return value
    elif key in _INT_RANGES:
        try:
            lo, hi = _INT_RANGES[key]
            return min(max(int(value), lo), hi)
        except (TypeError, ValueError):
            pass
    elif isinstance(default, bool):
        if isinstance(value, bool):
            return value
    elif isinstance(default, str):
        if isinstance(value, str):
            return value
    log.warning("Ungültiger Wert für %r (%r) — Default %r wird genutzt", key, value, default)
    return default


def validate_hotkey(hotkey: str) -> bool:
    import keyboard

    try:
        keyboard.parse_hotkey(hotkey)
        return True
    except ValueError:
        return False


def save_config(cfg: dict) -> None:
    try:
        CONFIG_PATH.write_text(
            json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    except OSError as exc:
        log.error("config.json konnte nicht gespeichert werden: %s", exc)


def load_api_key() -> str | None:
    """Liest den Key bei jedem Aufruf neu, damit .env-Änderungen ohne Neustart greifen.

    Reihenfolge: Projekt-.env → zentrale _secrets/.env → Umgebungsvariable.
    Platzhalter-Werte werden übersprungen.
    """
    candidates = []
    for env_path in (ENV_PATH, SECRETS_ENV_PATH):
        if env_path.exists():
            candidates.append(dotenv_values(env_path).get("OPENAI_API_KEY"))
    candidates.append(os.environ.get("OPENAI_API_KEY"))
    for candidate in candidates:
        candidate = (candidate or "").strip()
        if candidate and not any(m in candidate.upper() for m in _PLACEHOLDER_MARKERS):
            return candidate
    return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Config:", json.dumps(load_config(), indent=2, ensure_ascii=False))
    print("API-Key gefunden:", "ja" if load_api_key() else "nein (fehlt oder Platzhalter)")
