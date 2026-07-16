"""Offline-Tests fuer den KI-Cleanup (OpenAI-Client gemockt, kein Netz)."""

from types import SimpleNamespace

import cleaner
import config


def _fake_response(content: str, finish_reason: str = "stop"):
    return SimpleNamespace(
        choices=[SimpleNamespace(
            message=SimpleNamespace(content=content),
            finish_reason=finish_reason,
        )]
    )


class _FakeOpenAI:
    """Faengt den create()-Aufruf ab; Verhalten pro Test via Klassenattribut."""

    letzte_kwargs: dict = {}
    antwort = None
    fehler: Exception | None = None

    def __init__(self, **kwargs):
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        _FakeOpenAI.letzte_kwargs = kwargs
        if _FakeOpenAI.fehler is not None:
            raise _FakeOpenAI.fehler
        return _FakeOpenAI.antwort


def _cleaner(monkeypatch) -> cleaner.Cleaner:
    monkeypatch.setattr(cleaner, "OpenAI", _FakeOpenAI)
    monkeypatch.setattr(cleaner.config, "load_api_key", lambda: "sk-test")
    _FakeOpenAI.letzte_kwargs = {}
    _FakeOpenAI.fehler = None
    return cleaner.Cleaner(dict(config.DEFAULTS))


def test_max_tokens_wird_uebergeben(monkeypatch):
    c = _cleaner(monkeypatch)
    _FakeOpenAI.antwort = _fake_response("sauberer Text")

    assert c.clean("ähm roher Text") == "sauberer Text"
    assert _FakeOpenAI.letzte_kwargs["max_completion_tokens"] == 4000


def test_api_fehler_liefert_rohtext(monkeypatch):
    c = _cleaner(monkeypatch)
    _FakeOpenAI.fehler = RuntimeError("HTTP 429: rate limit")

    assert c.clean("ähm roher Text") == "ähm roher Text"


def test_abgeschnittene_antwort_liefert_rohtext(monkeypatch):
    """finish_reason=length hiesse Textverlust — dann muss der Rohtext kommen."""
    c = _cleaner(monkeypatch)
    _FakeOpenAI.antwort = _fake_response("abgeschnittener Anf", finish_reason="length")

    assert c.clean("ähm roher Text") == "ähm roher Text"
