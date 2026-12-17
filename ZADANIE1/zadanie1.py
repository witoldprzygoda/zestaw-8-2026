"""Zadanie 1: dyktafon z rozpoznawaniem mowy (faster-whisper, na procesorze).

Uruchomienie: python -m ZADANIE1.zadanie1
"""

import os
import queue
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from ZADANIE1.dyktafon import (CZESTOTLIWOSC, Bufor, czas_krotki, do_srt, do_tekstu,
                               nazwa_jezyka, poziom_db, statystyki, wczytaj_wav)

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")   # ostrzezenie Windows o pamieci podrecznej

MODELE = {"tiny": "75 MB", "base": "145 MB", "small": "480 MB", "medium": "1,5 GB", "turbo": "1,6 GB"}
WYBOR_JEZYKA = {"automatycznie": None, "polski": "pl", "angielski": "en", "niemiecki": "de",
                "francuski": "fr", "hiszpański": "es", "ukraiński": "uk"}
TLO = "#f6f8fa"


class Aplikacja:
    def __init__(self, okno):
        self.okno = okno
        okno.title("Dyktafon z Whisperem")
        okno.configure(bg=TLO)
        okno.minsize(860, 480)

        self.bufor = Bufor()          # nagranie z mikrofonu
        self.strumien = None          # otwarty strumien z mikrofonu (gdy trwa nagrywanie)
        self.poziom = -60.0           # ostatni poziom glosnosci w dBFS
        self.audio = None             # dzwiek do rozpoznania: tablica 16 kHz albo sciezka pliku
        self.dlugosc_audio = 0.0
        self.modele = {}              # wczytane modele Whisper (wczytanie trwa kilka sekund)
        self.watek = None
        self.kolejka = queue.Queue()  # wiadomosci od watku rozpoznawania dla okna
        self.fragmenty = []
        self.start_rozpoznawania = 0.0

        # ---- pasek ustawien
        gora = tk.Frame(okno, bg=TLO)
        gora.pack(fill="x", padx=12, pady=(12, 4))
        tk.Label(gora, text="Model:", bg=TLO).pack(side="left")
        self.model = tk.StringVar(value="small")
        ttk.Combobox(gora, textvariable=self.model, values=list(MODELE), width=8,
                     state="readonly").pack(side="left", padx=(4, 16))
        tk.Label(gora, text="Język:", bg=TLO).pack(side="left")
        self.jezyk = tk.StringVar(value="automatycznie")
        ttk.Combobox(gora, textvariable=self.jezyk, values=list(WYBOR_JEZYKA), width=14,
                     state="readonly").pack(side="left", padx=(4, 16))
        self.tlumacz = tk.BooleanVar(value=False)
        ttk.Checkbutton(gora, text="tłumacz na angielski", variable=self.tlumacz).pack(side="left")
        tk.Label(gora, text="Podpowiedzi:", bg=TLO).pack(side="left", padx=(16, 4))
        self.podpowiedzi = tk.StringVar()
        ttk.Entry(gora, textvariable=self.podpowiedzi, width=18).pack(side="left", fill="x", expand=True)

        # ---- przyciski, czas nagrania i miernik poziomu
        srodek = tk.Frame(okno, bg=TLO)
        srodek.pack(fill="x", padx=12, pady=4)
        self.przycisk_nagr = tk.Button(srodek, text="●  Nagrywaj", width=12, bg="#cf222e", fg="white",
                                       activebackground="#a40e26", relief="flat",
                                       command=self.przelacz_nagrywanie)
        self.przycisk_nagr.pack(side="left")
        ttk.Button(srodek, text="Otwórz plik…", command=self.otworz_plik).pack(side="left", padx=6)
        ttk.Button(srodek, text="▶ Odsłuchaj", command=self.odsluchaj).pack(side="left")
        self.przycisk_rozp = tk.Button(srodek, text="Rozpoznaj mowę", width=15, bg="#1f6feb", fg="white",
                                       activebackground="#0b4fbf", relief="flat", command=self.rozpoznaj)
        self.przycisk_rozp.pack(side="left", padx=6)
        self.licznik = tk.Label(srodek, text="00:00", font=("Consolas", 16), bg=TLO)
        self.licznik.pack(side="left", padx=(12, 6))
        self.miernik = tk.Canvas(srodek, width=150, height=16, bg="#d0d7de", highlightthickness=0)
        self.miernik.pack(side="left")
        self.pasek_poziomu = self.miernik.create_rectangle(0, 0, 0, 16, fill="#2da44e", width=0)

        self.zrodlo = tk.Label(okno, text="Nagraj coś albo otwórz plik dźwiękowy.", bg=TLO,
                               fg="#57606a", anchor="w")
        self.zrodlo.pack(fill="x", padx=12)

        # ---- wynik
        ramka = tk.Frame(okno)
        ramka.pack(fill="both", expand=True, padx=12, pady=6)
        self.tekst = tk.Text(ramka, wrap="word", font=("Segoe UI", 11), height=12, padx=8, pady=6)
        przewijanie = ttk.Scrollbar(ramka, command=self.tekst.yview)
        self.tekst.configure(yscrollcommand=przewijanie.set)
        przewijanie.pack(side="right", fill="y")
        self.tekst.pack(side="left", fill="both", expand=True)
        self.tekst.tag_configure("czas", foreground="#8250df", font=("Consolas", 10))

        self.postep = ttk.Progressbar(okno, maximum=1000)
        self.postep.pack(fill="x", padx=12)
        self.info = tk.Label(okno, text="", bg=TLO, anchor="w", font=("Segoe UI", 10, "bold"))
        self.info.pack(fill="x", padx=12, pady=(4, 0))

        dol = tk.Frame(okno, bg=TLO)
        dol.pack(fill="x", padx=12, pady=(4, 12))
        ttk.Button(dol, text="Zapisz .txt", command=lambda: self.zapisz("txt")).pack(side="left")
        ttk.Button(dol, text="Zapisz .srt", command=lambda: self.zapisz("srt")).pack(side="left", padx=6)
        self.status = tk.Label(dol, text="", bg=TLO, fg="#57606a", anchor="e")
        self.status.pack(side="right")

        self.odswiez()

    # ------------------------------------------------------------------ nagrywanie
    def przelacz_nagrywanie(self):
        import sounddevice as sd

        # tu kod:
        # Gdy self.strumien jest None (nie nagrywamy):
        #   1. wyczysc self.bufor,
        #   2. utworz strumien sd.InputStream(samplerate=CZESTOTLIWOSC, channels=1, dtype="float32",
        #      callback=self._blok), zapamietaj go w self.strumien i wywolaj jego metode start(),
        #   3. ustaw napis przycisku self.przycisk_nagr na "■  Stop", a etykiety self.zrodlo
        #      na "Nagrywanie z mikrofonu…".
        # W przeciwnym razie: stop() i close() strumienia, self.strumien = None, napis "●  Nagrywaj"
        # oraz self.ustaw_audio(self.bufor.probki(), "nagranie z mikrofonu").
        pass

    def _blok(self, dane, ramki, czas, stan):
        """Wywolywana przez biblioteke dzwiekowa w jej wlasnym watku dla kazdego bloku probek."""
        # tu kod: dopisz blok do self.bufor i zapamietaj jego glosnosc (poziom_db) w self.poziom
        pass

    # ------------------------------------------------------------------ zrodlo dzwieku
    def otworz_plik(self, sciezka=None):
        sciezka = sciezka or filedialog.askopenfilename(
            filetypes=[("Dźwięk", "*.wav *.mp3 *.m4a *.ogg *.flac"), ("Wszystkie pliki", "*.*")])
        if not sciezka:
            return
        if sciezka.lower().endswith(".wav"):
            audio = wczytaj_wav(sciezka)
        else:
            from faster_whisper import decode_audio
            audio = decode_audio(sciezka, sampling_rate=CZESTOTLIWOSC)
        self.ustaw_audio(audio, Path(sciezka).name)

    def ustaw_audio(self, audio, opis):
        self.audio = audio
        self.dlugosc_audio = len(audio) / CZESTOTLIWOSC
        self.zrodlo.config(text=f"Źródło: {opis}, {czas_krotki(self.dlugosc_audio)}")

    def odsluchaj(self):
        import sounddevice as sd

        if self.audio is not None and len(self.audio):
            sd.play(self.audio, CZESTOTLIWOSC)

    # ------------------------------------------------------------------ rozpoznawanie
    def rozpoznaj(self):
        # tu kod:
        # 1. bez dzwieku (self.audio jest None albo pusty) tylko komunikat w self.status i koniec,
        # 2. jesli watek rozpoznawania jeszcze dziala (self.watek.is_alive()), nic nie rob,
        # 3. wyczysc pole self.tekst, liste self.fragmenty i pasek self.postep, wylacz przycisk
        #    self.przycisk_rozp (state="disabled"), zapamietaj czas startu w self.start_rozpoznawania,
        # 4. uruchom threading.Thread(target=self._rozpoznawaj, args=(...), daemon=True) z nazwa modelu,
        #    kodem jezyka (WYBOR_JEZYKA), zadaniem "translate" albo "transcribe", podpowiedziami
        #    (tekst z pola self.podpowiedzi albo None, gdy pole jest puste) i dzwiekiem self.audio.
        pass

    def _rozpoznawaj(self, nazwa, jezyk, zadanie, podpowiedzi, audio):
        """Dziala w osobnym watku; z oknem rozmawia tylko przez kolejke."""
        # tu kod (dziala w osobnym watku: zadnych zmian w oknie, tylko self.kolejka.put((rodzaj, dane))):
        # 1. jesli modelu nazwa nie ma w self.modele: komunikat ("status", ...) i
        #    WhisperModel(nazwa, device="cpu", compute_type="int8") z pakietu faster_whisper,
        # 2. fragmenty, info = model.transcribe(audio, language=jezyk, task=zadanie,
        #    hotwords=podpowiedzi, beam_size=5, vad_filter=True), potem ("jezyk", info),
        # 3. kazdy fragment osobno jako ("fragment", fragment), na koniec ("koniec", None),
        # 4. kazdy wyjatek jako ("blad", tekst bledu).
        pass

    def _sprawdz_kolejke(self):
        # tu kod: odbierz wszystkie wiadomosci z self.kolejka (get_nowait az do queue.Empty):
        # "status"   -> tekst w self.status,
        # "jezyk"    -> np. "Język: polski (99,9%)" w self.info (nazwa_jezyka, info.language_probability),
        # "fragment" -> dopisz do self.fragmenty i do pola self.tekst jako "[00:05] tekst"
        #               (czas ze znacznikiem "czas"), przesun pasek self.postep (koniec fragmentu
        #               wzgledem self.dlugosc_audio, skala 0..1000),
        # "koniec"   -> statystyki, czas rozpoznawania w self.info, wlaczenie przycisku self.przycisk_rozp,
        # "blad"     -> komunikat w self.status i wlaczenie przycisku.
        pass

    # ------------------------------------------------------------------ zapis i odswiezanie
    def zapisz(self, rodzaj):
        if not self.fragmenty:
            self.status.config(text="Nie ma jeszcze czego zapisać.")
            return
        sciezka = filedialog.asksaveasfilename(defaultextension="." + rodzaj,
                                               filetypes=[(rodzaj.upper(), "*." + rodzaj)])
        if not sciezka:
            return
        tresc = do_srt(self.fragmenty) if rodzaj == "srt" else do_tekstu(self.fragmenty) + "\n"
        Path(sciezka).write_text(tresc, encoding="utf-8")
        self.status.config(text=f"Zapisano {Path(sciezka).name}")

    def odswiez(self):
        """Co 100 ms: licznik czasu, miernik poziomu i wiadomosci od watku rozpoznawania."""
        if self.strumien is not None:
            self.licznik.config(text=czas_krotki(self.bufor.dlugosc))
            szer = 150 * (self.poziom + 60) / 60
            kolor = "#2da44e" if self.poziom < -12 else "#d4a72c" if self.poziom < -3 else "#cf222e"
            self.miernik.coords(self.pasek_poziomu, 0, 0, szer, 16)
            self.miernik.itemconfig(self.pasek_poziomu, fill=kolor)
        else:
            self.licznik.config(text=czas_krotki(self.dlugosc_audio))
            self.miernik.coords(self.pasek_poziomu, 0, 0, 0, 16)
        self._sprawdz_kolejke()
        self.okno.after(100, self.odswiez)


if __name__ == "__main__":
    okno = tk.Tk()
    Aplikacja(okno)
    okno.mainloop()
