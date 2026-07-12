"""Spracherkennung über die OpenAI-Audio-API."""

import io
import logging

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
)

import config

log = logging.getLogger(__name__)

REQUEST_TIMEOUT = 30.0


class TranscriptionError(Exception):
    """API-Fehler mit nutzerlesbarer Meldung."""


class Transcriber:
    def __init__(self, cfg: dict):
        self._cfg = cfg

    def transcribe(self, wav_bytes: bytes) -> str:
        api_key = config.load_api_key()
        if api_key is None:
            raise TranscriptionError(config.API_KEY_MISSING_MSG)
        kwargs = {}
        if self._cfg["language"] != "auto":
            kwargs["language"] = self._cfg["language"]
        if self._cfg["vocabulary_hint"]:
            kwargs["prompt"] = self._cfg["vocabulary_hint"]
        # Client pro Request, damit ein geänderter Key in .env sofort greift.
        client = OpenAI(api_key=api_key, timeout=REQUEST_TIMEOUT)
        try:
            result = client.audio.transcriptions.create(
                model=self._cfg["transcription_model"],
                file=("aufnahme.wav", io.BytesIO(wav_bytes), "audio/wav"),
                **kwargs,
            )
        except AuthenticationError as exc:
            raise TranscriptionError("OpenAI-API-Key ungültig.") from exc
        except APITimeoutError as exc:
            raise TranscriptionError("OpenAI antwortet nicht (Timeout).") from exc
        except APIConnectionError as exc:
            raise TranscriptionError("Keine Internetverbindung.") from exc
        except APIStatusError as exc:
            raise TranscriptionError(f"OpenAI-Fehler ({exc.status_code}).") from exc
        return (result.text or "").strip()


if __name__ == "__main__":
    import sys
    from pathlib import Path

    logging.basicConfig(level=logging.INFO)
    wav_path = Path(sys.argv[1]) if len(sys.argv) > 1 else config.LAST_RECORDING_PATH
    try:
        text = Transcriber(config.load_config()).transcribe(wav_path.read_bytes())
        print("Transkript:", text)
    except (OSError, TranscriptionError) as exc:
        print("Fehler:", exc)
