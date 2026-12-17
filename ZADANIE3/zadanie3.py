"""Zadanie 3: wyscig predkosci na zbiorze Mandelbrota.

Uruchomienie:
    python -m ZADANIE3.zadanie3            pomiary w biezacym Pythonie -> ZADANIE3/wyniki/wyniki_<wersja>.json
    python -m ZADANIE3.zadanie3 --maly     szybka proba na malym obrazie (bez zapisu)
    python -m ZADANIE3.zadanie3 --raport   WYNIKI.md, wykres.png i mandelbrot.png ze wszystkich zapisanych pomiarow
"""

import argparse
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

from ZADANIE3 import mandelbrot as m

KATALOG = Path(__file__).parent
WYNIKI = KATALOG / "wyniki"
SZER, WYS, MAX_ITER = 800, 600, 256

METODY = [
    ("czysty Python", m.mandelbrot_python),
    ("NumPy", m.mandelbrot_numpy),
    ("Numba", m.mandelbrot_numba),
    ("Numba równolegle", m.mandelbrot_numba_rownolegle),
    ("wątki", m.mandelbrot_watki),
    ("procesy", m.mandelbrot_procesy),
    ("podinterpretery", m.mandelbrot_interpretery),
]


def gil_wlaczony():
    """True w zwyklym Pythonie, False w wersji bez GIL (np. 3.14t)."""
    return getattr(sys, "_is_gil_enabled", lambda: True)()


def znacznik():
    """Krotka nazwa interpretera, np. 'py3.14' albo 'py3.14t' (bez GIL)."""
    wersja = f"py{sys.version_info.major}.{sys.version_info.minor}"
    return wersja if gil_wlaczony() else wersja + "t"


def zmierz(funkcja, *argumenty, powtorzenia=3):
    """Najkrotszy czas z kilku powtorzen (w sekundach) i wynik ostatniego wywolania."""
    # tu kod


def pomiary(szer, wys, max_iter, powtorzenia=3, wypisuj=print):
    """Lista slownikow {'metoda', 'czas', 'zgodny'}; Numba dodatkowo z czasem pierwszego wywolania."""
    wyniki, wzorzec = [], None
    for nazwa, funkcja in METODY:
        if nazwa.startswith("Numba") and m.numba is None:
            wypisuj(f"{nazwa:32s} pominięte: brak Numby")
            continue
        if nazwa == "podinterpretery" and m.InterpreterPoolExecutor is None:
            wypisuj(f"{nazwa:32s} pominięte: wymaga Pythona 3.14")
            continue
        if nazwa.startswith("Numba"):
            czas, _ = zmierz(funkcja, szer, wys, max_iter, powtorzenia=1)     # z kompilacja
            wyniki.append({"metoda": nazwa + " (1. wywołanie)", "czas": czas, "zgodny": True})
            wypisuj(f"{nazwa + ' (1. wywołanie)':32s} {czas:9.4f} s")
        czas, obraz = zmierz(funkcja, szer, wys, max_iter, powtorzenia=powtorzenia)
        if wzorzec is None:
            wzorzec = obraz
        zgodny = bool(np.array_equal(obraz, wzorzec))
        wyniki.append({"metoda": nazwa, "czas": czas, "zgodny": zgodny})
        wypisuj(f"{nazwa:32s} {czas:9.4f} s  {'' if zgodny else 'WYNIK INNY NIZ W CZYSTYM PYTHONIE!'}")
    return wyniki, wzorzec


def przyspieszenie(wyniki):
    """Slownik metoda -> ile razy szybciej niz czysty Python w tym samym interpreterze."""
    # tu kod


def tabela_md(serie):
    """Tabela Markdown: wiersze to metody, kolumny to interpretery (czas i przyspieszenie).

    serie: slownik znacznik -> lista wynikow z pomiary(), np. {'py3.14': [...], 'py3.14t': [...]}
    """
    znaczniki = list(serie)
    metody = []
    for z in znaczniki:
        for w in serie[z]:
            if w["metoda"] not in metody:
                metody.append(w["metoda"])
    wiersze = ["| metoda | " + " | ".join(f"{z} czas [s] | {z} przysp." for z in znaczniki) + " |",
               "|---|" + "---:|---:|" * len(znaczniki)]
    for metoda in metody:
        komorki = []
        for z in znaczniki:
            czasy = {w["metoda"]: w["czas"] for w in serie[z]}
            if metoda in czasy:
                komorki += [f"{czasy[metoda]:.4f}", f"{przyspieszenie(serie[z])[metoda]:.1f}×"]
            else:
                komorki += ["-", "-"]
        wiersze.append(f"| {metoda} | " + " | ".join(komorki) + " |")
    return "\n".join(wiersze)


def kolory(obraz, max_iter):
    """Iteracje -> obraz RGB (uint8); punkty zbioru czarne, otoczenie w barwach mapy 'magma'."""
    from matplotlib import colormaps

    t = np.log1p(obraz) / np.log1p(max_iter)
    rgb = (colormaps["magma"](t)[:, :, :3] * 255).astype(np.uint8)
    rgb[obraz == max_iter] = 0
    return rgb


def opis_srodowiska():
    numba = m.numba.__version__ if m.numba else "brak"
    return (f"Python {platform.python_version()} ({'z GIL' if gil_wlaczony() else 'bez GIL'}), "
            f"{platform.system()} {platform.release()}, rdzenie logiczne: {os.cpu_count()}, "
            f"procesor: {platform.processor() or platform.machine()}, NumPy {np.__version__}, Numba {numba}")


def raport():
    """WYNIKI.md, wykres.png i mandelbrot.png z zapisanych plikow wynikow."""
    import matplotlib
    import matplotlib.ticker
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pliki = sorted(WYNIKI.glob("wyniki_*.json"))
    if not pliki:
        sys.exit("Brak pomiarow: najpierw uruchom python -m ZADANIE3.zadanie3")
    dane = {p.stem.removeprefix("wyniki_"): json.loads(p.read_text(encoding="utf-8")) for p in pliki}
    serie = {z: d["wyniki"] for z, d in dane.items()}

    tekst = ["# Wyniki: zbiór Mandelbrota", ""]
    for z, d in dane.items():
        tekst.append(f"- **{z}**: {d['srodowisko']}; obraz {d['szer']}×{d['wys']}, max_iter {d['max_iter']}")
    plik = KATALOG / "WYNIKI.md"
    wnioski = "## Wnioski\n\n(tu wpisz wnioski)\n"
    if plik.exists() and "## Wnioski" in plik.read_text(encoding="utf-8"):     # wnioski zostaja
        wnioski = plik.read_text(encoding="utf-8").split("## Wnioski", 1)[1]
        wnioski = "## Wnioski" + wnioski
    tekst += ["", tabela_md(serie), "", wnioski]
    plik.write_text("\n".join(tekst), encoding="utf-8")

    metody = [w["metoda"] for w in next(iter(serie.values())) if "1. wyw" not in w["metoda"]]
    fig, os_x = plt.subplots(figsize=(9, 0.25 * len(metody) * len(serie) + 1.4))
    wysokosc = 0.8 / len(serie)
    barwy = ["#1f6feb", "#cf222e", "#2da44e", "#8250df"]
    for k, (z, wyniki) in enumerate(serie.items()):
        czasy = {w["metoda"]: w["czas"] for w in wyniki}
        y = [i + k * wysokosc for i, met in enumerate(metody) if met in czasy]
        x = [czasy[met] for met in metody if met in czasy]
        os_x.barh(y, x, height=wysokosc, color=barwy[k % 4], label=z)
        for yy, xx in zip(y, x):
            os_x.text(xx * 1.08, yy, f"{xx:.3f} s", va="center", fontsize=8)
    os_x.set_yticks([i + 0.4 - wysokosc / 2 for i in range(len(metody))], metody)
    os_x.invert_yaxis()
    os_x.set_xscale("log")
    najwiekszy = max(w["czas"] for wyniki in serie.values() for w in wyniki)
    os_x.set_xlim(right=najwiekszy * 3)
    os_x.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    os_x.set_xlabel("czas [s], skala logarytmiczna (mniej = lepiej)")
    os_x.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(serie), frameon=False)
    os_x.set_title("Zbiór Mandelbrota: czas obliczeń", loc="right")
    fig.tight_layout()
    fig.savefig(KATALOG / "wykres.png", dpi=120)

    d = next(iter(dane.values()))
    obraz = m.mandelbrot_numpy(d["szer"], d["wys"], d["max_iter"])
    plt.imsave(KATALOG / "mandelbrot.png", kolory(obraz, d["max_iter"]))
    print("zapisano WYNIKI.md, wykres.png i mandelbrot.png w katalogu", KATALOG)


def main():
    parser = argparse.ArgumentParser(description="Wyścig prędkości na zbiorze Mandelbrota")
    parser.add_argument("--maly", action="store_true", help="szybka próba na małym obrazie")
    parser.add_argument("--raport", action="store_true", help="tabela i wykresy z zapisanych pomiarów")
    parser.add_argument("--powtorzenia", type=int, default=3)
    arg = parser.parse_args()
    if arg.raport:
        raport()
        return
    szer, wys, max_iter = (200, 150, 100) if arg.maly else (SZER, WYS, MAX_ITER)
    print(opis_srodowiska())
    print(f"obraz {szer}×{wys}, max_iter {max_iter}, najlepszy czas z {arg.powtorzenia} powtórzeń\n")
    wyniki, _ = pomiary(szer, wys, max_iter, arg.powtorzenia)
    print("\nprzyspieszenie względem czystego Pythona:")
    for metoda, ile in przyspieszenie(wyniki).items():
        print(f"{metoda:32s} {ile:7.1f}×")
    if not arg.maly:
        WYNIKI.mkdir(exist_ok=True)
        plik = WYNIKI / f"wyniki_{znacznik()}.json"
        plik.write_text(json.dumps({"srodowisko": opis_srodowiska(), "szer": szer, "wys": wys,
                                    "max_iter": max_iter, "wyniki": wyniki}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
        print("\nzapisano", plik.relative_to(KATALOG.parent))


if __name__ == "__main__":
    main()
