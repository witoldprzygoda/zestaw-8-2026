"""Zbior Mandelbrota w czystym Pythonie: bez NumPy i innych rozszerzen w C.

Ten modul mozna wczytac takze w podinterpreterze (InterpreterPoolExecutor), w ktorym
NumPy nie dziala.
"""

OBSZAR = (-2.2, 0.8, -1.2, 1.2)          # x_min, x_max, y_min, y_max na plaszczyznie zespolonej


def wspolrzedne(szer, wys, obszar=OBSZAR):
    """Listy wspolrzednych x (szer wartosci) i y (wys wartosci) srodkow pikseli."""
    x_min, x_max, y_min, y_max = obszar
    xs = [x_min + (x_max - x_min) * (i + 0.5) / szer for i in range(szer)]
    ys = [y_max - (y_max - y_min) * (j + 0.5) / wys for j in range(wys)]
    return xs, ys


def iteracje(cr, ci, max_iter):
    """Liczba iteracji z -> z*z + c (z0 = 0), zanim |z| przekroczy 2; najwyzej max_iter."""
    # tu kod


def podziel(wys, n):
    """Wiersze 0..wys-1 rozdzielone na n czesci na przemian: [0, n, 2n, ...], [1, n+1, ...], ...

    Wiersze ze srodka obrazu licza sie najdluzej; na przemian kazda czesc dostaje ich tyle samo.
    """
    # tu kod


def pasek(wiersze, szer, wys, max_iter, obszar=OBSZAR):
    """Wybrane wiersze obrazu: lista par (numer wiersza, lista iteracji). Czysty Python."""
    # tu kod
