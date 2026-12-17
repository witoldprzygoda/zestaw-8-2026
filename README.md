# Zestaw 8 - Język Python

Trzy programy: dyktafon z rozpoznawaniem mowy, kamera śledząca dłoń i wyścig prędkości obliczeń.
Pełna treść zadań znajduje się w dokumencie PDF zestawu. W każdym zadaniu logika jest w osobnym
module (z testami), a okno albo program pomiarowy tylko z niej korzysta.

## Zawartość repozytorium

| Katalog    | Logika (testowana)            | Program        | Pliki pomocnicze                        | Testy                       | Punkty |
|------------|-------------------------------|----------------|-----------------------------------------|-----------------------------|--------|
| `ZADANIE1` | `dyktafon.py`                 | `zadanie1.py`  | `przyklad_pl.wav`, `przyklad_en.wav`    | `tests/test_dyktafon.py`    | 1,5    |
| `ZADANIE2` | `dlon.py`                     | `zadanie2.py`  | `przyklad_dlon.png`                     | `tests/test_dlon.py`        | 1,5    |
| `ZADANIE3` | `czysty.py`, `mandelbrot.py`  | `zadanie3.py`  |                                         | `tests/test_mandelbrot.py`  | 2      |

Programy uruchamiamy z głównego katalogu repozytorium:

```
python -m ZADANIE1.zadanie1
python -m ZADANIE2.zadanie2                              # kamera nr 0
python -m ZADANIE2.zadanie2 ZADANIE2/przyklad_dlon.png   # bez kamery
python -m ZADANIE3.zadanie3                              # pomiary
python -m ZADANIE3.zadanie3 --raport                     # WYNIKI.md i wykresy
```

## Przygotowanie

```
python -m pip install -r requirements.txt
```

Przy pierwszym rozpoznawaniu mowy program pobiera wybrany model Whisper (od 75 MB do 1,6 GB),
a przy pierwszym uruchomieniu kamery model dłoni MediaPipe (8 MB). Ograniczenie `av<19` w pliku
`requirements.txt` jest potrzebne, bo pakiet av w wersji 19 nie współpracuje jeszcze z faster-whisper.

## Uruchamianie testów

```
python -m pytest              # wszystkie testy
python -m pytest ZADANIE2     # testy jednego zadania
python -m pytest -v           # z listą poszczególnych testów
```

Testy sprawdzają tylko logikę: nie otwierają okien, nie używają mikrofonu, kamery ani modeli.
Nie zmieniaj plików z testami ani nazw funkcji podanych w treści.
