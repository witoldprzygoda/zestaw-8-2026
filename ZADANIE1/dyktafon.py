"""Logika dyktafonu: czasy, napisy SRT, statystyki, pliki WAV, bufor nagrania.

Modul nie korzysta z okien ani z modelu Whisper, dlatego mozna go testowac:
python -m pytest ZADANIE1
"""

import math
import wave
from collections import namedtuple

import numpy as np

CZESTOTLIWOSC = 16000          # Whisper oczekuje dzwieku 16 kHz, mono

# Fragment nagrania tak jak zwraca go faster-whisper (atrybuty start, end, text)
Fragment = namedtuple("Fragment", "start end text")

JEZYKI = {
    "pl": "polski", "en": "angielski", "de": "niemiecki", "fr": "francuski",
    "es": "hiszpański", "it": "włoski", "uk": "ukraiński", "ru": "rosyjski",
    "cs": "czeski", "sk": "słowacki", "ja": "japoński", "zh": "chiński",
}


def nazwa_jezyka(kod):
    """'pl' -> 'polski'; nieznany kod zwracany bez zmian."""
    return JEZYKI.get(kod, kod)


def czas_srt(sekundy):
    """12.5 -> '00:00:12,500' (format znacznika czasu w plikach SRT)."""
    # tu kod


def czas_krotki(sekundy):
    """75.9 -> '01:15'; od godziny wzwyz '1:02:03' (sekundy obciete)."""
    # tu kod


def do_srt(fragmenty):
    """Napisy SRT: numer, 'start --> koniec', tekst i pusta linia."""
    # tu kod


def do_tekstu(fragmenty, z_czasami=False):
    """Caly tekst; z_czasami=True daje linie w postaci '[00:05] tekst'."""
    # tu kod


def statystyki(fragmenty):
    """(liczba slow, czas mowy w sekundach, slowa na minute)."""
    # tu kod


def poziom_db(probki):
    """Glosnosc w dBFS (wartosc skuteczna sygnalu); cisza daje -60."""
    # tu kod


def wczytaj_wav(sciezka):
    """Plik WAV (16 bitow) -> tablica float32 mono 16 kHz o wartosciach w [-1, 1]."""
    # tu kod


def zapisz_wav(sciezka, probki, czestotliwosc=CZESTOTLIWOSC):
    """Tablica float w [-1, 1] -> plik WAV 16-bitowy mono."""
    calkowite = np.clip(np.round(np.asarray(probki) * 32767), -32768, 32767).astype(np.int16)
    with wave.open(str(sciezka), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(czestotliwosc)
        w.writeframes(calkowite.tobytes())


class Bufor:
    """Kolejne bloki probek z mikrofonu, sklejane w jedno nagranie."""

    def __init__(self, czestotliwosc=CZESTOTLIWOSC):
        self.czestotliwosc = czestotliwosc
        self.bloki = []

    def dodaj(self, blok):
        # kopia, bo biblioteka dzwiekowa uzywa tego samego bufora dla kolejnych blokow
        # tu kod (uwaga: biblioteka dzwiekowa nadpisuje ten sam blok, trzeba zapamietac kopie)
        pass

    def wyczysc(self):
        self.bloki = []

    @property
    def dlugosc(self):
        """Dlugosc nagrania w sekundach."""
        # tu kod

    def probki(self):
        # tu kod
        pass
