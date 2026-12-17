"""Logika zadania 2: efekty obrazu, palce i gesty dloni, rysowanie palcem, licznik klatek.

Modul nie korzysta z kamery ani z MediaPipe, dlatego mozna go testowac:
python -m pytest ZADANIE2

Klatka to tablica NumPy o ksztalcie (wysokosc, szerokosc, 3), typ uint8, kolejnosc kanalow BGR
(tak jak zwraca ja OpenCV). Punkty dloni to lista 21 par (x, y) w pikselach.
"""

import math
from collections import deque

import cv2
import numpy as np

# Numery punktow dloni w modelu MediaPipe
NADGARSTEK = 0
KONCE = (4, 8, 12, 16, 20)          # koniuszki: kciuk, wskazujacy, srodkowy, serdeczny, maly
STAWY = (3, 6, 10, 14, 18)          # staw ponizej koniuszka (dla kciuka staw 3, dla innych PIP)
PODSTAWA_WSKAZUJACEGO = 5
SRODEK_DLONI = 9                    # podstawa palca srodkowego
PODSTAWA_MALEGO = 17

EFEKTY = ["brak", "czerwony", "zielony", "niebieski", "szarość", "negatyw", "kontury", "komiks"]

GESTY = {
    (0, 0, 0, 0, 0): "pięść",
    (1, 1, 1, 1, 1): "otwarta dłoń",
    (0, 1, 0, 0, 0): "wskazujący",
    (0, 1, 1, 0, 0): "znak V",
    (0, 1, 0, 0, 1): "rogi",
    (0, 1, 1, 1, 0): "trzy palce",
}


# ---------------------------------------------------------------------- efekty
def efekt(klatka, nazwa):
    """Nowa klatka z efektem; klatka wejsciowa sie nie zmienia."""
    # tu kod


# ---------------------------------------------------------------------- punkty dloni
def na_piksele(punkty, szer, wys):
    """Punkty o wspolrzednych 0..1 (jak w MediaPipe) -> calkowite piksele wewnatrz klatki."""
    # tu kod


def palce(punkty):
    """Krotka 5 wartosci 0/1: czy wyprostowany jest kciuk, wskazujacy, srodkowy, serdeczny, maly."""
    # tu kod


def gest(punkty):
    """Nazwa gestu, np. 'pięść', 'wskazujący', 'kciuk w górę', '4 palce'."""
    # tu kod


# ---------------------------------------------------------------------- rysowanie palcem
class Wygladzanie:
    """Usrednianie wykladnicze polozenia punktu (mniej drgan przy rysowaniu)."""

    def __init__(self, alfa=0.5):
        self.alfa = alfa
        self.punkt = None

    def nowy(self, punkt):
        # tu kod
        pass

    def resetuj(self):
        self.punkt = None


class Rysunek:
    """Kreski rysowane palcem; kazda kreska to lista punktow (x, y)."""

    def __init__(self, min_odstep=3):
        self.min_odstep = min_odstep
        self.kreski = []
        self.pioro_w_dol = False

    def dodaj(self, punkt):
        # tu kod
        pass

    def podnies(self):
        # tu kod
        pass

    def cofnij(self):
        # tu kod
        pass

    def wyczysc(self):
        self.kreski = []
        self.pioro_w_dol = False

    def rysuj(self, klatka, kolor=(0, 215, 255), grubosc=6):
        """Rysuje wszystkie kreski na klatce (zmienia ja) i zwraca ja."""
        # tu kod


# ---------------------------------------------------------------------- liczba klatek na sekunde
class LicznikFPS:
    """Liczba klatek na sekunde, srednio z ostatnich n klatek."""

    def __init__(self, n=30):
        self.czasy = deque(maxlen=n)

    def tik(self, czas):
        # tu kod
        pass
