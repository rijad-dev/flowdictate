"""Mikrofon-Aufnahme: 16-kHz-Mono-Rohdaten sammeln, als WAV-Bytes ausgeben."""

import io
import threading
import wave
from array import array

import sounddevice as sd

CHANNELS = 1
BYTES_PER_SAMPLE = 2  # int16
INT16_FULL_SCALE = 32767
LEVEL_STRIDE = 4  # nur jedes 4. Sample prüfen — Peak bleibt bei Sprache stabil


def chunk_level(chunk: bytes, stride: int = LEVEL_STRIDE) -> float:
    """Peak eines rohen int16-mono-Blocks, normiert auf 0.0-1.0."""
    usable = len(chunk) - (len(chunk) % 2)
    if usable == 0:
        return 0.0
    samples = array("h", chunk[:usable])
    peak = max(abs(s) for s in samples[::stride])
    return min(1.0, peak / INT16_FULL_SCALE)


class RecorderError(Exception):
    """Aufnahme-Fehler mit nutzerlesbarer Meldung."""


class Recorder:
    def __init__(self, sample_rate: int, max_seconds: int):
        self.sample_rate = sample_rate
        self._max_frames = sample_rate * max_seconds
        self._stream = None
        self._chunks: list[bytes] = []
        self._frames = 0
        self._last_chunk: bytes = b""
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            if self._stream is not None:
                return
            self._chunks = []
            self._frames = 0
            self._last_chunk = b""
            try:
                stream = sd.RawInputStream(
                    samplerate=self.sample_rate,
                    channels=CHANNELS,
                    dtype="int16",
                    callback=self._on_audio,
                )
                stream.start()
            except (sd.PortAudioError, ValueError) as exc:
                raise RecorderError(
                    "Kein Mikrofon verfügbar — Gerät und Mikrofonzugriff in den "
                    "Windows-Einstellungen (Datenschutz) prüfen."
                ) from exc
            self._stream = stream

    def _on_audio(self, indata, frames, time_info, status) -> None:
        # Läuft im PortAudio-Callback-Thread: nur Bytes kopieren.
        data = bytes(indata)
        self._chunks.append(data)
        self._last_chunk = data
        self._frames += frames
        if self._frames >= self._max_frames:
            raise sd.CallbackStop  # Backstop; regulärer Auto-Stopp läuft über den Timer.

    @property
    def is_recording(self) -> bool:
        return self._stream is not None

    def get_level(self) -> float:
        """Aktueller Mikrofonpegel 0.0-1.0; lockfrei (nur atomare Ref-Reads)."""
        if self._stream is None:
            return 0.0
        return chunk_level(self._last_chunk)

    def stop(self) -> tuple[bytes, float]:
        """Stoppt die Aufnahme; gibt (WAV-Bytes, Dauer in Sekunden) zurück."""
        with self._lock:
            stream, self._stream = self._stream, None
            chunks, self._chunks = self._chunks, []
            frames, self._frames = self._frames, 0
            self._last_chunk = b""
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except sd.PortAudioError:
                pass
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(CHANNELS)
            wav.setsampwidth(BYTES_PER_SAMPLE)
            wav.setframerate(self.sample_rate)
            wav.writeframes(b"".join(chunks))
        return buf.getvalue(), frames / self.sample_rate


if __name__ == "__main__":
    import time
    from pathlib import Path

    print("Geräte:", sd.query_devices(kind="input"))
    rec = Recorder(sample_rate=16000, max_seconds=10)
    rec.start()
    print("Aufnahme läuft 3 Sekunden — bitte sprechen …")
    time.sleep(3)
    wav_bytes, duration = rec.stop()
    out = Path(__file__).resolve().parent.parent / "test.wav"
    out.write_bytes(wav_bytes)
    print(f"OK: {duration:.2f}s -> {out} ({len(wav_bytes)} Bytes)")
