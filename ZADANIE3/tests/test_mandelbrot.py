import numpy as np
import pytest

from ZADANIE3 import mandelbrot as m
from ZADANIE3.czysty import iteracje, pasek, podziel, wspolrzedne
from ZADANIE3.zadanie3 import kolory, przyspieszenie, tabela_md, zmierz

S, W, I = 48, 36, 60


@pytest.mark.parametrize("cr, ci, n", [
    (0.0, 0.0, 50),        # punkt staly z = 0
    (-1.0, 0.0, 50),       # cykl 0, -1, 0, -1, ...
    (0.0, 1.0, 50),        # cykl i, -1+i, -i, -1+i, ...
    (0.25, 0.0, 50),       # brzeg zbioru, ciag rosnie do 1/2
    (1.0, 0.0, 3),         # 0, 1, 2, 5: |5|^2 > 4 w kroku 3
    (2.0, 0.0, 2),         # 0, 2, 6
    (-2.0, 0.0, 50),       # 0, -2, 2, 2, ... (|z|^2 = 4 to jeszcze nie ucieczka)
    (-2.1, 0.0, 1),        # |-2.1|^2 > 4 juz w kroku 1
    (0.26, 0.0, 30),
])
def test_iteracje(cr, ci, n):
    assert iteracje(cr, ci, 50) == n


def test_wspolrzedne():
    xs, ys = wspolrzedne(4, 2, (-2.0, 2.0, -1.0, 1.0))
    assert xs == pytest.approx([-1.5, -0.5, 0.5, 1.5])
    assert ys == pytest.approx([0.5, -0.5])          # y maleje w dol obrazu


def test_podziel():
    assert podziel(10, 3) == [[0, 3, 6, 9], [1, 4, 7], [2, 5, 8]]
    assert podziel(2, 4) == [[0], [1]]
    czesci = podziel(101, 8)
    assert sorted(j for c in czesci for j in c) == list(range(101))


def test_pasek():
    wynik = pasek([1, 0], 4, 2, 10, (-2.0, 2.0, -1.0, 1.0))
    assert [j for j, _ in wynik] == [1, 0]
    assert wynik[1][1] == [iteracje(x, 0.5, 10) for x in (-1.5, -0.5, 0.5, 1.5)]


@pytest.fixture(scope="module")
def wzorzec():
    return m.mandelbrot_python(S, W, I)


def test_python(wzorzec):
    assert isinstance(wzorzec, np.ndarray)
    assert wzorzec.shape == (W, S) and wzorzec.dtype == np.int32
    assert wzorzec[W // 2, S * 2 // 3] == I              # okolice c = 0 naleza do zbioru
    assert wzorzec[0, 0] < 5                             # rog obrazu ucieka szybko
    assert np.array_equal(wzorzec, wzorzec[::-1])        # symetria wzgledem osi rzeczywistej


@pytest.mark.parametrize("nazwa", ["numpy", "numba", "numba_rownolegle"])
def test_jeden_proces(wzorzec, nazwa):
    if nazwa.startswith("numba") and m.numba is None:
        pytest.skip("brak Numby")
    wynik = getattr(m, "mandelbrot_" + nazwa)(S, W, I)
    assert isinstance(wynik, np.ndarray) and wynik.shape == (W, S)
    assert np.array_equal(wynik, wzorzec)


@pytest.mark.parametrize("nazwa", ["watki", "procesy", "interpretery"])
def test_rownolegle(wzorzec, nazwa):
    if nazwa == "interpretery" and m.InterpreterPoolExecutor is None:
        pytest.skip("wymaga Pythona 3.14")
    wynik = getattr(m, "mandelbrot_" + nazwa)(S, W, I, 3)
    assert isinstance(wynik, np.ndarray) and wynik.shape == (W, S)
    assert np.array_equal(wynik, wzorzec)


def test_zmierz():
    czas, wynik = zmierz(sum, [1, 2, 3], powtorzenia=2)
    assert wynik == 6 and 0 <= czas < 1


WYNIKI = [{"metoda": "czysty Python", "czas": 2.0, "zgodny": True},
          {"metoda": "NumPy", "czas": 0.5, "zgodny": True},
          {"metoda": "wątki", "czas": 2.5, "zgodny": True}]


def test_przyspieszenie():
    assert przyspieszenie(WYNIKI) == {"czysty Python": 1.0, "NumPy": 4.0, "wątki": 0.8}


def test_tabela_md():
    drugi = [{"metoda": "czysty Python", "czas": 4.0, "zgodny": True},
             {"metoda": "wątki", "czas": 1.0, "zgodny": True}]
    assert tabela_md({"py3.14": WYNIKI, "py3.14t": drugi}).splitlines() == [
        "| metoda | py3.14 czas [s] | py3.14 przysp. | py3.14t czas [s] | py3.14t przysp. |",
        "|---|---:|---:|---:|---:|",
        "| czysty Python | 2.0000 | 1.0× | 4.0000 | 1.0× |",
        "| NumPy | 0.5000 | 4.0× | - | - |",
        "| wątki | 2.5000 | 0.8× | 1.0000 | 4.0× |",
    ]


def test_kolory():
    obraz = np.array([[0, 5], [60, 60]], dtype=np.int32)
    rgb = kolory(obraz, 60)
    assert rgb.shape == (2, 2, 3) and rgb.dtype == np.uint8
    assert rgb[1, 0].tolist() == [0, 0, 0]               # punkty zbioru czarne
    assert rgb[0, 1].sum() > rgb[0, 0].sum()             # wiecej iteracji = jasniej
