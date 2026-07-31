"""Offline-Tests: Pegelberechnung (recorder.chunk_level) und Balken-Logik (overlay)."""

import array

import overlay
import recorder


def _pcm(*samples: int) -> bytes:
    return array.array("h", samples).tobytes()


# -- chunk_level -------------------------------------------------------------


def test_chunk_level_stille_ist_null():
    assert recorder.chunk_level(_pcm(*[0] * 64)) == 0.0


def test_chunk_level_vollaussteuerung_ist_eins():
    assert recorder.chunk_level(_pcm(*[32767] * 64)) == 1.0


def test_chunk_level_negative_spitze_gedeckelt():
    assert recorder.chunk_level(_pcm(*[-32768] * 64)) == 1.0


def test_chunk_level_halbpegel():
    level = recorder.chunk_level(_pcm(*[16384] * 64))
    assert 0.45 < level < 0.55


def test_chunk_level_leerer_input():
    assert recorder.chunk_level(b"") == 0.0


def test_chunk_level_ungerade_bytes_ignoriert_rest():
    assert recorder.chunk_level(b"\x01") == 0.0


# -- shape_level -------------------------------------------------------------


def test_shape_level_gate_unterdrueckt_rauschen():
    assert overlay.shape_level(0.0) == 0.0
    assert overlay.shape_level(overlay.LEVEL_GATE / 2) == 0.0


def test_shape_level_kurve():
    assert overlay.shape_level(1.0) == 1.0
    assert overlay.shape_level(0.25) > 0.25


# -- bar_heights -------------------------------------------------------------


def test_bar_heights_anzahl():
    assert len(overlay.bar_heights(0.5, frame=7)) == overlay.BAR_COUNT


def test_bar_heights_ruhe_ist_minimum():
    for frame in range(0, 40, 3):
        assert all(
            h == overlay.BAR_MIN_HEIGHT for h in overlay.bar_heights(0.0, frame)
        )


def test_bar_heights_in_grenzen():
    for frame in range(41):
        for h in overlay.bar_heights(1.0, frame):
            assert overlay.BAR_MIN_HEIGHT <= h <= overlay.BAR_MAX_HEIGHT


def test_bar_heights_laut_hoeher_als_leise():
    for frame in range(0, 40, 5):
        laut = overlay.bar_heights(0.9, frame)
        leise = overlay.bar_heights(0.1, frame)
        assert all(hl > hq for hl, hq in zip(laut, leise))
