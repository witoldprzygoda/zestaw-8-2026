"""Zadanie 2: kamera, ktora widzi dlon (OpenCV + MediaPipe).

Uruchomienie:
    python -m ZADANIE2.zadanie2             obraz z kamery nr 0
    python -m ZADANIE2.zadanie2 1           obraz z kamery nr 1
    python -m ZADANIE2.zadanie2 film.mp4    plik wideo albo zdjecie zamiast kamery
"""

import sys
import time
import tkinter as tk
import urllib.request
from datetime import datetime
from pathlib import Path
from tkinter import ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

from ZADANIE2.dlon import EFEKTY, LicznikFPS, Rysunek, Wygladzanie, efekt, gest, na_piksele, palce

KATALOG = Path(__file__).parent
MODEL = KATALOG / "hand_landmarker.task"
ADRES_MODELU = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
                "hand_landmarker/float16/latest/hand_landmarker.task")
SZER, WYS = 640, 480
POLACZENIA = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10),
              (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (0, 17),
              (17, 18), (18, 19), (19, 20)]
KOLORY_PIORA = {"żółty": (0, 215, 255), "czerwony": (60, 30, 230), "zielony": (80, 200, 60),
                "niebieski": (255, 140, 30), "biały": (255, 255, 255)}
NAZWY_PALCOW = ["kciuk", "wskaz.", "środk.", "serd.", "mały"]
TLO = "#f6f8fa"


# ---------------------------------------------------------------------- MediaPipe
def utworz_wykrywacz():
    """Model MediaPipe wykrywajacy 21 punktow dloni; pobierany przy pierwszym uruchomieniu (8 MB)."""
    if not MODEL.exists():
        urllib.request.urlretrieve(ADRES_MODELU, MODEL)
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision

    opcje = vision.HandLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO, num_hands=1, min_hand_detection_confidence=0.6)
    return vision.HandLandmarker.create_from_options(opcje)


def wykryj(wykrywacz, klatka, czas_ms):
    """Punkty pierwszej wykrytej dloni jako 21 par (x, y) w zakresie 0..1 albo None."""
    import mediapipe as mp

    rgb = cv2.cvtColor(klatka, cv2.COLOR_BGR2RGB)
    wynik = wykrywacz.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), czas_ms)
    if not wynik.hand_landmarks:
        return None
    return [(p.x, p.y) for p in wynik.hand_landmarks[0]]


def rysuj_szkielet(klatka, punkty):
    for a, b in POLACZENIA:
        cv2.line(klatka, punkty[a], punkty[b], (255, 255, 255), 2, cv2.LINE_AA)
    for i, p in enumerate(punkty):
        kolor = (0, 0, 255) if i in (4, 8, 12, 16, 20) else (255, 120, 0)
        cv2.circle(klatka, p, 5, kolor, -1, cv2.LINE_AA)


# ---------------------------------------------------------------------- zrodlo obrazu
def dopasuj(klatka):
    """Klatka dowolnego rozmiaru -> SZER x WYS, z zachowaniem proporcji (szare pasy)."""
    wys, szer = klatka.shape[:2]
    if (szer, wys) == (SZER, WYS):
        return klatka
    skala = min(SZER / szer, WYS / wys)
    mala = cv2.resize(klatka, (round(szer * skala), round(wys * skala)), interpolation=cv2.INTER_AREA)
    wynik = np.full((WYS, SZER, 3), 40, dtype=np.uint8)
    y, x = (WYS - mala.shape[0]) // 2, (SZER - mala.shape[1]) // 2
    wynik[y:y + mala.shape[0], x:x + mala.shape[1]] = mala
    return wynik


class Zrodlo:
    """Kamera (numer), plik wideo (odtwarzany w kolko) albo zdjecie (ta sama klatka)."""

    def __init__(self, nazwa):
        self.zdjecie = None
        self.kamera = nazwa.isdigit()
        if nazwa.lower().endswith((".jpg", ".jpeg", ".png", ".bmp")):
            self.zdjecie = cv2.imdecode(np.fromfile(nazwa, dtype=np.uint8), cv2.IMREAD_COLOR)
            self.przechwyt = None
        elif self.kamera:
            api = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY   # szybsze otwarcie w Windows
            self.przechwyt = cv2.VideoCapture(int(nazwa), api)
            self.przechwyt.set(cv2.CAP_PROP_FRAME_WIDTH, SZER)
            self.przechwyt.set(cv2.CAP_PROP_FRAME_HEIGHT, WYS)
        else:
            self.przechwyt = cv2.VideoCapture(nazwa)

    def czytaj(self):
        if self.zdjecie is not None:
            return self.zdjecie.copy()
        ok, klatka = self.przechwyt.read()
        if not ok and not self.kamera:                       # koniec filmu: od poczatku
            self.przechwyt.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, klatka = self.przechwyt.read()
        return klatka if ok else None

    def zamknij(self):
        if self.przechwyt is not None:
            self.przechwyt.release()


# ---------------------------------------------------------------------- okno
class Aplikacja:
    def __init__(self, okno, zrodlo="0"):
        self.okno = okno
        okno.title("Kamera, która widzi dłoń")
        okno.configure(bg=TLO)
        self.nazwa_zrodla = zrodlo
        self.zrodlo = None
        self.wykrywacz = None
        self.rysunek = Rysunek()
        self.wygladzanie = Wygladzanie(alfa=0.5)
        self.fps = LicznikFPS()
        self.t0 = time.perf_counter()
        self.ostatni_czas = -1
        self.otwarta_od = None            # od kiedy widac otwarta dlon (czyszczenie po 1 s)
        self.ostatnia = None              # ostatnia pokazana klatka (do zdjecia)

        self.foto = ImageTk.PhotoImage(Image.new("RGB", (SZER, WYS), (32, 32, 32)))   # pusty ekran
        self.ekran = tk.Label(okno, image=self.foto, bg="#202020")
        self.ekran.pack(side="left", padx=12, pady=12)

        panel = tk.Frame(okno, bg=TLO)
        panel.pack(side="left", fill="y", padx=(0, 12), pady=12)
        self.przycisk = tk.Button(panel, text="▶  Start", width=16, bg="#1f6feb", fg="white",
                                  activebackground="#0b4fbf", relief="flat", command=self.start_stop)
        self.przycisk.pack(anchor="w")
        self.napis_zrodla = tk.Label(panel, bg=TLO, fg="#57606a",
                                     text=f"źródło: {'kamera ' + zrodlo if zrodlo.isdigit() else Path(zrodlo).name}")
        self.napis_zrodla.pack(anchor="w", pady=(2, 8))

        tk.Label(panel, text="Efekt", bg=TLO, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.efekt = tk.StringVar(value="brak")
        siatka = tk.Frame(panel, bg=TLO)
        siatka.pack(anchor="w")
        for i, nazwa in enumerate(EFEKTY):
            ttk.Radiobutton(siatka, text=nazwa, value=nazwa, variable=self.efekt).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 10))

        self.lustro = tk.BooleanVar(value=zrodlo.isdigit())
        self.sledz = tk.BooleanVar(value=True)
        self.rysuj = tk.BooleanVar(value=True)
        for tekst, zmienna in [("lustrzane odbicie", self.lustro), ("śledź dłoń", self.sledz),
                               ("rysuj palcem", self.rysuj)]:
            ttk.Checkbutton(panel, text=tekst, variable=zmienna).pack(anchor="w")

        tk.Label(panel, text="Pióro", bg=TLO, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(8, 0))
        self.kolor = tk.StringVar(value="żółty")
        kolory = tk.Frame(panel, bg=TLO)
        kolory.pack(anchor="w")
        for nazwa, (b, g, r) in KOLORY_PIORA.items():
            tk.Radiobutton(kolory, value=nazwa, variable=self.kolor, indicatoron=False, width=2,
                           bg=f"#{r:02x}{g:02x}{b:02x}", selectcolor=f"#{r:02x}{g:02x}{b:02x}",
                           relief="flat", offrelief="flat", overrelief="raised").pack(side="left", padx=1)
        przyciski = tk.Frame(panel, bg=TLO)
        przyciski.pack(anchor="w", pady=6)
        ttk.Button(przyciski, text="Cofnij kreskę", command=self.rysunek.cofnij).pack(side="left")
        ttk.Button(przyciski, text="Wyczyść", command=self.rysunek.wyczysc).pack(side="left", padx=4)
        ttk.Button(panel, text="Zrób zdjęcie", command=self.zdjecie).pack(anchor="w")

        tk.Label(panel, text="Dłoń", bg=TLO, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(12, 0))
        self.napis_gestu = tk.Label(panel, text="-", bg=TLO, font=("Segoe UI", 18, "bold"), fg="#8250df")
        self.napis_gestu.pack(anchor="w")
        rzad = tk.Frame(panel, bg=TLO)
        rzad.pack(anchor="w", pady=4)
        self.napisy_palcow = []
        for nazwa in NAZWY_PALCOW:
            n = tk.Label(rzad, text=nazwa, width=6, bg="#d0d7de", fg="#57606a", font=("Segoe UI", 8))
            n.pack(side="left", padx=1)
            self.napisy_palcow.append(n)
        tk.Label(panel, text="Rysowanie: wyprostuj sam palec wskazujący.\n"
                             "Otwarta dłoń przez sekundę czyści rysunek.",
                 bg=TLO, fg="#57606a", justify="left").pack(anchor="w", pady=(4, 0))
        self.napis_fps = tk.Label(panel, text="", bg=TLO, fg="#57606a", font=("Consolas", 10))
        self.napis_fps.pack(anchor="sw", side="bottom")
        self.status = tk.Label(panel, text="", bg=TLO, fg="#57606a")
        self.status.pack(anchor="sw", side="bottom")

        okno.protocol("WM_DELETE_WINDOW", self.zamknij)

    # ------------------------------------------------------------------ sterowanie
    def start_stop(self):
        if self.zrodlo is None:
            if self.wykrywacz is None:
                self.wykrywacz = utworz_wykrywacz()
            self.zrodlo = Zrodlo(self.nazwa_zrodla)
            self.przycisk.config(text="■  Stop")
            self.klatka()
        else:
            self.zrodlo.zamknij()
            self.zrodlo = None
            self.przycisk.config(text="▶  Start")

    def zamknij(self):
        if self.zrodlo is not None:
            self.zrodlo.zamknij()
        self.okno.destroy()

    def czas_ms(self):
        """Znacznik czasu dla MediaPipe: milisekundy, zawsze rosnace."""
        self.ostatni_czas = max(self.ostatni_czas + 1, int((time.perf_counter() - self.t0) * 1000))
        return self.ostatni_czas

    # ------------------------------------------------------------------ petla obrazu
    def klatka(self):
        if self.zrodlo is None:
            return
        # tu kod:
        # 1. klatka ze zrodla (self.zrodlo.czytaj()); gdy jest None, pomin kroki 2-7,
        # 2. dopasuj(klatka) i, jesli zaznaczono self.lustro, cv2.flip(klatka, 1),
        # 3. jesli zaznaczono self.sledz: wykryj(self.wykrywacz, klatka, self.czas_ms()) i zamiana
        #    wyniku na piksele (na_piksele); bez dloni punkty = None,
        # 4. obraz = efekt(klatka, self.efekt.get()),
        # 5. self.obsluz_dlon(punkty), rysunek piorem w kolorze KOLORY_PIORA[self.kolor.get()],
        #    szkielet dloni (rysuj_szkielet), gdy dlon wykryto,
        # 6. self.pokaz(obraz),
        # 7. liczba klatek na sekunde (self.fps.tik(time.perf_counter())) w self.napis_fps.
        # Na koniec zawsze: self.okno.after(5, self.klatka).
        pass

    def obsluz_dlon(self, punkty):
        # tu kod:
        # 1. nazwa gestu w self.napis_gestu ("brak dłoni", gdy punkty sa None),
        # 2. etykiety self.napisy_palcow: zielone dla palcow wyprostowanych, szare dla pozostalych,
        # 3. przy zaznaczonym self.rysuj i gescie "wskazujący" punkt 8 (koniuszek palca),
        #    wygladzony przez self.wygladzanie, trafia do self.rysunek; w przeciwnym razie
        #    pioro sie podnosi, a wygladzanie zaczyna od nowa,
        # 4. otwarta dlon trzymana dluzej niz sekunde czysci rysunek (self.otwarta_od).
        pass

    def pokaz(self, obraz):
        # tu kod: obraz BGR -> RGB w self.ostatnia, ImageTk.PhotoImage zapamietany w self.foto
        # (inaczej zniknie z ekranu) i pokazany w etykiecie self.ekran (config(image=...)).
        pass

    def zdjecie(self):
        if self.ostatnia is not None:
            plik = KATALOG / f"zdjecie_{datetime.now():%Y%m%d_%H%M%S}.png"
            Image.fromarray(self.ostatnia).save(plik)
            self.status.config(text=f"zapisano {plik.name}")


if __name__ == "__main__":
    okno = tk.Tk()
    Aplikacja(okno, sys.argv[1] if len(sys.argv) > 1 else "0")
    okno.mainloop()
