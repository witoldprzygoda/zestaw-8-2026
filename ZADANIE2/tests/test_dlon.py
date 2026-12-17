import json
from pathlib import Path

import numpy as np
import pytest

from ZADANIE2.dlon import (EFEKTY, LicznikFPS, Rysunek, Wygladzanie, efekt, gest,
                           na_piksele, palce)

ZDJECIA = json.loads((Path(__file__).parent / "punkty_dloni.json").read_text())


def punkty_ze_zdjecia(nazwa):
    """Punkty wykryte przez MediaPipe na przykladowych zdjeciach, w pikselach."""
    szer, wys = ZDJECIA[nazwa]["wh"]
    return na_piksele(ZDJECIA[nazwa]["p"], szer, wys)


def klatka_testowa():
    k = np.zeros((4, 6, 3), dtype=np.uint8)
    k[:, :, 0] = 10      # niebieski
    k[:, :, 1] = 100     # zielony
    k[:, :, 2] = 200     # czerwony
    return k


# ---------------------------------------------------------------- efekty
def test_efekt_brak_to_kopia():
    k = klatka_testowa()
    w = efekt(k, "brak")
    assert np.array_equal(w, k) and w is not k


@pytest.mark.parametrize("nazwa, oczekiwany", [("czerwony", (0, 0, 200)),
                                               ("zielony", (0, 100, 0)),
                                               ("niebieski", (10, 0, 0))])
def test_efekty_kanalow(nazwa, oczekiwany):
    k = klatka_testowa()
    w = efekt(k, nazwa)
    assert tuple(w[2, 3]) == oczekiwany
    assert tuple(k[2, 3]) == (10, 100, 200)          # oryginal bez zmian


def test_szarosc():
    w = efekt(klatka_testowa(), "szarość")
    assert w.shape == (4, 6, 3) and w.dtype == np.uint8
    assert tuple(w[0, 0]) == (120, 120, 120)          # 0.114*10 + 0.587*100 + 0.299*200 = 119.6


def test_negatyw():
    assert tuple(efekt(klatka_testowa(), "negatyw")[1, 1]) == (245, 155, 55)


def test_kontury():
    k = np.zeros((40, 40, 3), dtype=np.uint8)
    k[10:30, 10:30] = 255                              # bialy kwadrat
    w = efekt(k, "kontury")
    assert w.shape == k.shape
    assert w[20, 20].sum() == 0 and w[2, 2].sum() == 0  # srodek i tlo bez krawedzi
    assert w[9:11, 15].max() == 255 or w[10:12, 15].max() == 255


def test_komiks():
    k = np.zeros((40, 40, 3), dtype=np.uint8)
    k[:, :] = (10, 100, 250)
    w = efekt(k, "komiks")
    assert tuple(w[20, 20]) == (32, 96, 224)


def test_wszystkie_efekty_zachowuja_ksztalt():
    k = np.random.default_rng(1).integers(0, 256, (24, 32, 3), dtype=np.uint8)
    for nazwa in EFEKTY:
        w = efekt(k, nazwa)
        assert w.shape == k.shape and w.dtype == np.uint8


def test_nieznany_efekt():
    with pytest.raises(ValueError):
        efekt(klatka_testowa(), "sepia")


# ---------------------------------------------------------------- punkty i gesty
def test_na_piksele():
    assert na_piksele([(0, 0), (0.5, 0.25), (1, 1), (-0.1, 1.2)], 640, 480) == \
        [(0, 0), (320, 120), (639, 479), (0, 479)]


@pytest.mark.parametrize("zdjecie, oczekiwane, nazwa", [
    ("pointing_up", (0, 1, 0, 0, 0), "wskazujący"),
    ("victory", (0, 1, 1, 0, 0), "znak V"),
    ("thumbs_up", (1, 0, 0, 0, 0), "kciuk w górę"),
    ("thumbs_down", (1, 0, 0, 0, 0), "kciuk w dół"),
])
def test_zdjecia(zdjecie, oczekiwane, nazwa):
    p = punkty_ze_zdjecia(zdjecie)
    assert palce(p) == oczekiwane
    assert gest(p) == nazwa


def dlon_schematyczna(wyprostowane):
    """Dlon skierowana palcami do gory; wyprostowane = krotka 5 wartosci 0/1."""
    p = [(0, 0)] * 21
    p[0] = (100, 300)
    podstawy = {1: 60, 2: 85, 3: 115, 4: 140}                       # x podstaw palcow 2-5
    for palec in range(1, 5):
        x = podstawy[palec]
        mcp, pip, dip, tip = 4 * palec + 1, 4 * palec + 2, 4 * palec + 3, 4 * palec + 4
        p[mcp] = (x, 200)
        if wyprostowane[palec]:
            p[pip], p[dip], p[tip] = (x, 160), (x, 130), (x, 100)
        else:
            p[pip], p[dip], p[tip] = (x, 170), (x, 190), (x, 215)       # zgiety do dloni
    p[1], p[2] = (70, 270), (45, 240)
    if wyprostowane[0]:
        p[3], p[4] = (25, 210), (5, 185)                                # kciuk odchylony
    else:
        p[3], p[4] = (60, 215), (80, 205)                               # kciuk na dloni
    return p


@pytest.mark.parametrize("uklad, nazwa", [
    ((0, 0, 0, 0, 0), "pięść"), ((1, 1, 1, 1, 1), "otwarta dłoń"),
    ((0, 1, 0, 0, 0), "wskazujący"), ((0, 1, 1, 0, 0), "znak V"),
    ((0, 1, 0, 0, 1), "rogi"), ((0, 1, 1, 1, 0), "trzy palce"),
    ((0, 1, 1, 1, 1), "4 palce"), ((1, 1, 0, 0, 0), "2 palce"),
    ((0, 0, 0, 0, 1), "1 palec"), ((1, 0, 0, 0, 0), "kciuk w górę"),
])
def test_gesty_schematyczne(uklad, nazwa):
    p = dlon_schematyczna(uklad)
    assert palce(p) == uklad
    assert gest(p) == nazwa


def test_palce_niezalezne_od_obrotu():
    p = dlon_schematyczna((0, 1, 1, 0, 0))
    obrocone = [(400 - y, x) for x, y in p]                          # obrot o 90 stopni
    assert palce(obrocone) == (0, 1, 1, 0, 0)


# ---------------------------------------------------------------- rysowanie
def test_wygladzanie():
    w = Wygladzanie(alfa=0.5)
    assert w.nowy((100, 100)) == (100, 100)
    assert w.nowy((200, 100)) == (150, 100)
    assert w.nowy((200, 100)) == (175, 100)
    w.resetuj()
    assert w.nowy((10, 20)) == (10, 20)


def test_rysunek_kreski():
    r = Rysunek(min_odstep=3)
    for p in [(10, 10), (11, 10), (20, 10), (30, 12)]:
        r.dodaj(p)
    r.podnies()
    r.dodaj((50, 50))
    r.dodaj((60, 50))
    assert r.kreski == [[(10, 10), (20, 10), (30, 12)], [(50, 50), (60, 50)]]
    r.cofnij()
    assert r.kreski == [[(10, 10), (20, 10), (30, 12)]]
    r.dodaj((5, 5))                                   # po cofnieciu zaczyna nowa kreske
    assert len(r.kreski) == 2
    r.wyczysc()
    assert r.kreski == []


def test_rysunek_rysuj():
    r = Rysunek()
    r.dodaj((10, 20))
    r.dodaj((50, 20))
    r.podnies()
    r.dodaj((30, 35))                                  # kreska z jednego punktu: kropka
    k = np.zeros((40, 60, 3), dtype=np.uint8)
    wynik = r.rysuj(k, kolor=(0, 0, 255), grubosc=4)
    assert wynik is k
    assert tuple(k[20, 30]) == (0, 0, 255)
    assert tuple(k[35, 30]) == (0, 0, 255)
    assert k[5, 5].sum() == 0


# ---------------------------------------------------------------- licznik klatek
def test_licznik_fps():
    f = LicznikFPS(n=5)
    assert f.tik(0.0) == 0
    assert f.tik(0.1) == pytest.approx(10)
    for t in (0.2, 0.3, 0.4):
        f.tik(t)
    assert f.tik(0.45) == pytest.approx(4 / 0.35)    # tylko 5 ostatnich czasow
