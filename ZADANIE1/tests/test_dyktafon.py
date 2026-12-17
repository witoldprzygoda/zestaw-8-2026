import wave

import numpy as np
import pytest

from ZADANIE1.dyktafon import (Bufor, Fragment, czas_krotki, czas_srt, do_srt, do_tekstu,
                               nazwa_jezyka, poziom_db, statystyki, wczytaj_wav, zapisz_wav)

FRAGMENTY = [
    Fragment(0.0, 5.5, " Dzień dobry, to jest nagranie."),
    Fragment(6.0, 11.5, " Model Whisper zamienia mowę na tekst. "),
    Fragment(61.25, 63.0, " Koniec."),
]


@pytest.mark.parametrize("kod, nazwa", [("pl", "polski"), ("en", "angielski"),
                                        ("uk", "ukraiński"), ("xx", "xx")])
def test_nazwa_jezyka(kod, nazwa):
    assert nazwa_jezyka(kod) == nazwa


@pytest.mark.parametrize("s, napis", [
    (0, "00:00:00,000"), (12.5, "00:00:12,500"), (61.25, "00:01:01,250"),
    (3725.0004, "01:02:05,000"), (59.9996, "00:01:00,000"), (0.001, "00:00:00,001"),
])
def test_czas_srt(s, napis):
    assert czas_srt(s) == napis


def test_czas_srt_ujemny():
    with pytest.raises(ValueError):
        czas_srt(-1)


@pytest.mark.parametrize("s, napis", [(0, "00:00"), (9.99, "00:09"), (75.9, "01:15"),
                                      (3599, "59:59"), (3723, "1:02:03")])
def test_czas_krotki(s, napis):
    assert czas_krotki(s) == napis


def test_do_srt():
    assert do_srt(FRAGMENTY) == (
        "1\n00:00:00,000 --> 00:00:05,500\nDzień dobry, to jest nagranie.\n\n"
        "2\n00:00:06,000 --> 00:00:11,500\nModel Whisper zamienia mowę na tekst.\n\n"
        "3\n00:01:01,250 --> 00:01:03,000\nKoniec.\n")


def test_do_srt_pusty():
    assert do_srt([]) == ""


def test_do_tekstu():
    assert do_tekstu(FRAGMENTY) == ("Dzień dobry, to jest nagranie. "
                                    "Model Whisper zamienia mowę na tekst. Koniec.")


def test_do_tekstu_z_czasami():
    assert do_tekstu(FRAGMENTY, z_czasami=True) == (
        "[00:00] Dzień dobry, to jest nagranie.\n"
        "[00:06] Model Whisper zamienia mowę na tekst.\n"
        "[01:01] Koniec.")


def test_statystyki():
    assert statystyki(FRAGMENTY) == (12, 12.8, 56)
    assert statystyki([]) == (0, 0, 0)


def test_poziom_db():
    assert poziom_db(np.zeros(1000, dtype=np.float32)) == -60
    assert poziom_db(np.zeros(0)) == -60
    assert poziom_db(np.ones(100, dtype=np.float32)) == pytest.approx(0)
    assert poziom_db(np.full(100, 0.1, dtype=np.float32)) == pytest.approx(-20)
    sinus = np.sin(np.linspace(0, 200 * np.pi, 16000)).astype(np.float32)
    assert poziom_db(sinus) == pytest.approx(-3.01, abs=0.01)


def _zapisz_surowy(sciezka, dane, czestotliwosc, kanaly):
    with wave.open(str(sciezka), "wb") as w:
        w.setnchannels(kanaly)
        w.setsampwidth(2)
        w.setframerate(czestotliwosc)
        w.writeframes(np.asarray(dane, dtype=np.int16).tobytes())


def test_wczytaj_wav_mono_16k(tmp_path):
    plik = tmp_path / "a.wav"
    _zapisz_surowy(plik, [0, 16384, -32768, 32767], 16000, 1)
    x = wczytaj_wav(plik)
    assert x.dtype == np.float32
    assert x.tolist() == pytest.approx([0, 0.5, -1, 32767 / 32768])


def test_wczytaj_wav_stereo(tmp_path):
    plik = tmp_path / "b.wav"
    _zapisz_surowy(plik, [16384, 0, -16384, -16384], 16000, 2)   # (L, P), (L, P)
    assert wczytaj_wav(plik).tolist() == pytest.approx([0.25, -0.5])


def test_wczytaj_wav_przeprobkowanie(tmp_path):
    plik = tmp_path / "c.wav"
    _zapisz_surowy(plik, np.arange(0, 32000, 100), 32000, 1)       # 320 probek, 10 ms
    x = wczytaj_wav(plik)
    assert len(x) == 160
    assert x[0] == 0
    assert x[-1] == pytest.approx(31900 / 32768)
    assert np.all(np.diff(x) > 0)


def test_wczytaj_wav_8_bitow(tmp_path):
    plik = tmp_path / "d.wav"
    with wave.open(str(plik), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(8000)
        w.writeframes(bytes(10))
    with pytest.raises(ValueError):
        wczytaj_wav(plik)


def test_zapisz_i_wczytaj(tmp_path):
    plik = tmp_path / "e.wav"
    x = np.array([0, 0.25, -0.5, 1, -1, 2], dtype=np.float32)
    zapisz_wav(plik, x)
    with wave.open(str(plik)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 16000, 6)
    assert wczytaj_wav(plik).tolist() == pytest.approx([0, 0.25, -0.5, 1, -1, 1], abs=1e-4)


def test_bufor():
    b = Bufor()
    assert b.dlugosc == 0
    assert len(b.probki()) == 0
    blok = np.ones((8000, 1), dtype=np.float32)          # tak wyglada blok z mikrofonu
    b.dodaj(blok)
    blok[:] = 0.5                                        # biblioteka nadpisuje ten sam bufor
    b.dodaj(blok)
    assert b.dlugosc == 1.0
    x = b.probki()
    assert x.shape == (16000,)
    assert x[0] == 1 and x[-1] == 0.5
    b.wyczysc()
    assert b.dlugosc == 0
