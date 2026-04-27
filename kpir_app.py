#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Podatkowa Księga Przychodów i Rozchodów 2026
Generator pliku JPK_PKPIR(3) zgodny ze schematem XSD Ministerstwa Finansów
Broszura informacyjna dot. struktury JPK_PKPIR (3) – październik 2025
Obowiązuje od 01.01.2026 r.
"""

import json
import os
import sys
import csv
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from xml.etree import ElementTree as ET
from xml.dom import minidom


# ─── Stałe ────────────────────────────────────────────────────────────────────

DATA_FILE = "kpir_dane.json"
VERSION   = "1.1"

KOLUMNY_KPIR = {
    "K_1":   "Lp.",
    "K_2":   "Data zdarzenia",
    "K_3A":  "Nr dowodu księgowego",
    "K_3B":  "Numer KSeF (opcjonalny)",
    "K_4A":  "Kod kraju kontrahenta (opcjonalny)",
    "K_4B":  "NIP kontrahenta (opcjonalny)",
    "K_5A":  "Kontrahent – imię i nazwisko / firma",
    "K_5B":  "Kontrahent – adres",
    "K_6":   "Opis zdarzenia",
    "K_7":   "Sprzedaż towarów i usług (przychód)",
    "K_8":   "Pozostałe przychody",
    "K_9":   "Razem przychód (K_7 + K_8)",
    "K_10":  "Zakup towarów handl. i mat. wg cen zakupu",
    "K_11":  "Koszty uboczne zakupu",
    "K_12":  "Wynagrodzenia w gotówce i naturze",
    "K_13":  "Pozostałe wydatki (koszty)",
    "K_14":  "Razem wydatki (K_12 + K_13)",
    "K_15":  "Pole wolne – inne wydatki",
    "K_16A": "Koszty B+R – opis (opcjonalny)",
    "K_16B": "Koszty B+R – wartość (opcjonalny)",
    "K_17":  "Uwagi (opcjonalny)",
}


# ─── Pomocnicze ───────────────────────────────────────────────────────────────

def dec(v) -> Decimal:
    if v is None or v == "":
        return Decimal("0.00")
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fmt(v: Decimal) -> str:
    return str(v.quantize(Decimal("0.01")))


def dzisiaj() -> str:
    return date.today().isoformat()


def input_dec(prompt: str, domyslna: Decimal = Decimal("0.00")) -> Decimal:
    while True:
        raw = input(f"{prompt} [{fmt(domyslna)}]: ").strip()
        if raw == "":
            return domyslna
        try:
            return dec(raw)
        except Exception:
            print("  ⚠  Wpisz liczbę dziesiętną, np. 1234.56")


def input_date(prompt: str, domyslna: str = "") -> str:
    dom = domyslna or dzisiaj()
    while True:
        raw = input(f"{prompt} [{dom}]: ").strip()
        if raw == "":
            raw = dom
        try:
            datetime.strptime(raw, "%Y-%m-%d")
            return raw
        except ValueError:
            print("  ⚠  Format daty: RRRR-MM-DD")


def input_str(prompt: str, domyslna: str = "", wymagane: bool = False) -> str:
    while True:
        if domyslna:
            raw = input(f"{prompt} [{domyslna}]: ").strip()
            if raw == "":
                raw = domyslna
        else:
            raw = input(f"{prompt}: ").strip()
        if wymagane and not raw:
            print("  ⚠  To pole jest wymagane.")
        else:
            return raw


def oblicz_sumy(wpis: dict) -> dict:
    """Wylicza K_9 (razem przychód) i K_14 (razem wydatki K_12+K_13) wg schematu."""
    wpis["K_9"]  = fmt(dec(wpis.get("K_7")) + dec(wpis.get("K_8")))
    wpis["K_14"] = fmt(dec(wpis.get("K_12")) + dec(wpis.get("K_13")))
    return wpis


# ─── Przechowywanie danych ────────────────────────────────────────────────────

class BazaDanych:
    def __init__(self, sciezka: str = DATA_FILE):
        self.sciezka = sciezka
        self.dane = self._wczytaj()

    def _wczytaj(self) -> dict:
        if os.path.exists(self.sciezka):
            with open(self.sciezka, "r", encoding="utf-8") as f:
                d = json.load(f)
            if d.get("wpisy") and d["wpisy"] and "k_1" in d["wpisy"][0]:
                print("  ℹ  Migracja danych do formatu JPK_PKPIR(3)...")
                d["wpisy"] = [self._migruj_wpis(w) for w in d["wpisy"]]
            return d
        return {"podatnik": {}, "wpisy": [], "spisy": []}

    @staticmethod
    def _migruj_wpis(w: dict) -> dict:
        mapa = {
            "k_1": "K_1", "k_2": "K_2", "k_3": "K_3A",
            "k_4": "K_5A", "k_5": "K_5B", "k_6": "K_6",
            "k_7": "K_7",  "k_8": "K_8",  "k_9": "K_9",
            "k_10": "K_10", "k_11": "K_11", "k_12": "K_12",
            "k_13": "K_13", "k_14": "K_14", "k_15": "K_17",
        }
        nowy = {}
        for stary, nowy_k in mapa.items():
            if stary in w:
                nowy[nowy_k] = w[stary]
        nowy["K_14"] = fmt(dec(nowy.get("K_12")) + dec(nowy.get("K_13")))
        return nowy

    def zapisz(self):
        with open(self.sciezka, "w", encoding="utf-8") as f:
            json.dump(self.dane, f, ensure_ascii=False, indent=2)
        print(f"  ✓  Dane zapisane w: {self.sciezka}")

    @property
    def podatnik(self) -> dict:
        return self.dane.setdefault("podatnik", {})

    @podatnik.setter
    def podatnik(self, v: dict):
        self.dane["podatnik"] = v

    @property
    def wpisy(self) -> list:
        return self.dane.setdefault("wpisy", [])

    @property
    def spisy(self) -> list:
        return self.dane.setdefault("spisy", [])

    def dodaj_wpis(self, wpis: dict):
        wpis = oblicz_sumy(wpis)
        self.wpisy.append(wpis)
        self._numeruj()
        self.zapisz()

    def usun_wpis(self, lp: int) -> bool:
        for i, w in enumerate(self.wpisy):
            if w.get("K_1") == lp:
                self.wpisy.pop(i)
                self._numeruj()
                self.zapisz()
                return True
        return False

    def _numeruj(self):
        for i, w in enumerate(self.wpisy, start=1):
            w["K_1"] = i

    def filtruj(self, miesiac: Optional[str] = None, rok: Optional[str] = None) -> list:
        wynik = self.wpisy
        if rok:
            wynik = [w for w in wynik if str(w.get("K_2", "")).startswith(rok)]
        if miesiac:
            wynik = [w for w in wynik if str(w.get("K_2", ""))[5:7] == miesiac.zfill(2)]
        return wynik

    def sumy_okresu(self, wpisy: list) -> dict:
        klucze = ["K_7","K_8","K_9","K_10","K_11","K_12","K_13","K_14","K_15","K_16B"]
        s = {k: Decimal("0.00") for k in klucze}
        for w in wpisy:
            for k in klucze:
                s[k] += dec(w.get(k, 0))
        return {k: fmt(v) for k, v in s.items()}

    def dodaj_spis(self, data: str, wartosc: str):
        self.spisy.append({"P_5A": data, "P_5B": wartosc})
        self.zapisz()

    def usun_spis(self, idx: int) -> bool:
        if 0 <= idx < len(self.spisy):
            self.spisy.pop(idx)
            self.zapisz()
            return True
        return False


# ─── Menu i interakcja ────────────────────────────────────────────────────────

class Aplikacja:
    def __init__(self):
        self.db = BazaDanych()

    def run(self):
        self._baner()
        while True:
            self._menu_glowne()

    def _baner(self):
        print("\n" + "═"*64)
        print("  📒  KPiR 2026 – Podatkowa Księga Przychodów i Rozchodów")
        print("       Generator JPK_PKPIR(3) / wersja " + VERSION)
        print("═"*64)

    def _menu_glowne(self):
        print("""
┌──────────────────────────────────────────────┐
│  MENU GŁÓWNE                                 │
├──────────────────────────────────────────────┤
│  1  Dodaj wpis                               │
│  2  Przeglądaj wpisy                         │
│  3  Zestawienie / podsumowanie               │
│  4  Usuń wpis                                │
│  5  Eksport do CSV                           │
│  6  Generuj plik JPK_PKPIR(3)                │
│  7  Dane podatnika                           │
│  8  Spisy z natury                           │
│  0  Wyjście                                  │
└──────────────────────────────────────────────┘""")
        wybor = input("  Wybór: ").strip()
        akcje = {
            "1": self._dodaj_wpis,
            "2": self._przegladaj,
            "3": self._podsumowanie,
            "4": self._usun_wpis,
            "5": self._eksport_csv,
            "6": self._generuj_jpk,
            "7": self._dane_podatnika,
            "8": self._spisy_z_natury,
            "0": self._wyjscie,
        }
        akcje.get(wybor, lambda: print("  ⚠  Nieznana opcja."))()

    # ── Dodawanie wpisu ──────────────────────────────────────────────────────

    def _dodaj_wpis(self):
        print("\n── Nowy wpis ────────────────────────────────────────────")
        w = {}
        w["K_2"]  = input_date("Data zdarzenia (RRRR-MM-DD)")
        w["K_3A"] = input_str("Nr dowodu księgowego (K_3A)", wymagane=True)

        print("  Dane KSeF i kontrahenta:")
        w["K_3B"] = input_str("  Nr KSeF faktury (K_3B, opcjonalny)")
        w["K_4A"] = input_str("  Kod kraju NIP kontrahenta (K_4A, np. PL)")
        w["K_4B"] = input_str("  NIP kontrahenta (K_4B, opcjonalny)")
        w["K_5A"] = input_str("  Kontrahent – nazwa/imię (K_5A)")
        w["K_5B"] = input_str("  Kontrahent – adres (K_5B)")
        w["K_6"]  = input_str("Opis zdarzenia (K_6)", wymagane=True)

        print("\n  PRZYCHODY:")
        w["K_7"]  = fmt(input_dec("  K_7  Sprzedaż towarów i usług"))
        w["K_8"]  = fmt(input_dec("  K_8  Pozostałe przychody"))

        print("\n  ZAKUPY:")
        w["K_10"] = fmt(input_dec("  K_10 Zakup towarów/materiałów"))
        w["K_11"] = fmt(input_dec("  K_11 Koszty uboczne zakupu"))

        print("\n  KOSZTY (wchodzą do K_14):")
        w["K_12"] = fmt(input_dec("  K_12 Wynagrodzenia"))
        w["K_13"] = fmt(input_dec("  K_13 Pozostałe wydatki"))

        print("\n  POZOSTAŁE:")
        w["K_15"] = fmt(input_dec("  K_15 Pole wolne – inne wydatki"))

        br_opis = input_str("  K_16A Koszty B+R – opis (opcjonalny)")
        if br_opis:
            w["K_16A"] = br_opis[:256]
            w["K_16B"] = fmt(input_dec("  K_16B Koszty B+R – wartość"))
        else:
            w["K_16A"] = ""
            w["K_16B"] = "0.00"

        w["K_17"] = input_str("  K_17 Uwagi (opcjonalne)")

        self.db.dodaj_wpis(w)
        print(f"  ✓  Wpis Lp.{w['K_1']} │ K_9 (przychód): {w['K_9']} │ K_14 (wydatki): {w['K_14']}")

    # ── Przeglądanie ─────────────────────────────────────────────────────────

    def _przegladaj(self):
        rok  = input("\n  Filtr rok (RRRR, Enter = wszystkie): ").strip() or None
        mies = input("  Filtr miesiąc (1-12, Enter = wszystkie): ").strip() or None
        wpisy = self.db.filtruj(miesiac=mies, rok=rok)
        if not wpisy:
            print("  Brak wpisów.")
            return
        self._drukuj_tabele(wpisy)

    def _drukuj_tabele(self, wpisy: list):
        print("\n" + "─"*104)
        print(
            f"{'Lp':>4} {'Data':^10} {'Dowód':^18} {'Kontrahent':^22} "
            f"{'Opis':^22} {'K_9 Przychód':>13} {'K_14 Koszty':>12} {'K_10+K_11':>10}"
        )
        print("─"*104)
        for w in wpisy:
            zakupy = fmt(dec(w.get("K_10","0")) + dec(w.get("K_11","0")))
            print(
                f"{str(w.get('K_1','')):>4} "
                f"{str(w.get('K_2','')):^10} "
                f"{str(w.get('K_3A',''))[:18]:^18} "
                f"{str(w.get('K_5A',''))[:22]:^22} "
                f"{str(w.get('K_6',''))[:22]:^22} "
                f"{str(w.get('K_9','0.00')):>13} "
                f"{str(w.get('K_14','0.00')):>12} "
                f"{zakupy:>10}"
            )
        print("─"*104)
        print(f"  Łącznie wpisów: {len(wpisy)}")

    # ── Podsumowanie ─────────────────────────────────────────────────────────

    def _podsumowanie(self):
        rok = input("\n  Rok (RRRR, Enter = bieżący): ").strip() or str(date.today().year)
        wpisy = self.db.filtruj(rok=rok)
        if not wpisy:
            print(f"  Brak wpisów za rok {rok}.")
            return
        s = self.db.sumy_okresu(wpisy)
        kup = dec(s["K_10"]) + dec(s["K_11"]) + dec(s["K_14"]) + dec(s["K_15"])
        dochod = dec(s["K_9"]) - kup

        print(f"\n  ─── Zestawienie za rok {rok} ({len(wpisy)} wpisów) ─────────")
        print(f"  Sprzedaż towarów/usług    K_7 : {s['K_7']:>16}")
        print(f"  Pozostałe przychody       K_8 : {s['K_8']:>16}")
        print(f"  ══ RAZEM PRZYCHÓD         K_9 : {s['K_9']:>16}")
        print()
        print(f"  Zakup towarów/materiałów  K_10: {s['K_10']:>16}")
        print(f"  Koszty uboczne zakupu     K_11: {s['K_11']:>16}")
        print(f"  Wynagrodzenia             K_12: {s['K_12']:>16}")
        print(f"  Pozostałe wydatki         K_13: {s['K_13']:>16}")
        print(f"  ── Razem wydatki (12+13)  K_14: {s['K_14']:>16}")
        print(f"  Pole wolne                K_15: {s['K_15']:>16}")
        print(f"  Koszty B+R               K_16B: {s['K_16B']:>16}")
        print()
        print(f"  ── KUP (K_10+K_11+K_14+K_15)  : {fmt(kup):>16}")
        print(f"  ══ DOCHÓD / STRATA             : {fmt(dochod):>16}")

    # ── Usuwanie ─────────────────────────────────────────────────────────────

    def _usun_wpis(self):
        try:
            lp = int(input("\n  Lp. wpisu do usunięcia: ").strip())
        except ValueError:
            print("  ⚠  Podaj numer.")
            return
        if self.db.usun_wpis(lp):
            print(f"  ✓  Wpis {lp} usunięty.")
        else:
            print(f"  ⚠  Nie znaleziono wpisu Lp. {lp}.")

    # ── Eksport CSV ──────────────────────────────────────────────────────────

    def _eksport_csv(self):
        nazwa = input("\n  Nazwa pliku CSV [kpir_eksport.csv]: ").strip() or "kpir_eksport.csv"
        wpisy = self.db.wpisy
        if not wpisy:
            print("  ⚠  Brak wpisów.")
            return
        pola = list(KOLUMNY_KPIR.keys())
        with open(nazwa, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=pola, extrasaction="ignore")
            writer.writerow({k: KOLUMNY_KPIR[k] for k in pola})
            writer.writerows(wpisy)
        print(f"  ✓  Eksportowano {len(wpisy)} wpisów do: {nazwa}")

    # ── Dane podatnika ───────────────────────────────────────────────────────

    def _dane_podatnika(self):
        p = self.db.podatnik
        print("\n── Dane podatnika ────────────────────────────────────────")
        typ = input(
            f"  Typ podmiotu (1=osoba fizyczna, 2=firma) [{p.get('typ','1')}]: "
        ).strip() or p.get("typ", "1")
        p["typ"] = typ

        p["nip"] = input_str("NIP (10 cyfr, bez myślników)", p.get("nip", ""))

        if typ == "1":
            p["imie"]           = input_str("Imię pierwsze (max 30 zn.)",  p.get("imie",""))
            p["nazwisko"]       = input_str("Nazwisko (max 81 zn.)",        p.get("nazwisko",""))
            p["data_urodzenia"] = input_date("Data urodzenia",               p.get("data_urodzenia","1980-01-01"))
        else:
            p["pelna_nazwa"] = input_str("Pełna nazwa firmy (max 240 zn.)", p.get("pelna_nazwa",""))

        p["email"]   = input_str("E-mail (opcjonalny)",          p.get("email",""))
        p["telefon"] = input_str("Telefon (opcjonalny, max 16)", p.get("telefon",""))
        p["urzad"]   = input_str("Kod urzędu skarbowego (4 cyfry)", p.get("urzad",""))

        kasowy = input(
            f"  Metoda kasowa PIT? (1=TAK, Enter=NIE) [{p.get('kasowy_pit','')}]: "
        ).strip()
        p["kasowy_pit"] = "1" if kasowy == "1" else ""

        self.db.podatnik = p
        self.db.zapisz()

    # ── Spisy z natury ───────────────────────────────────────────────────────

    def _spisy_z_natury(self):
        print("""
── Spisy z natury (PKPIRSpis) ──────────────────────────
  1  Dodaj spis
  2  Przeglądaj spisy
  3  Usuń spis
  0  Powrót""")
        wybor = input("  Wybór: ").strip()
        if wybor == "1":
            data = input_date("  Data spisu (P_5A)")
            wart = fmt(input_dec("  Wartość w PLN (P_5B)"))
            self.db.dodaj_spis(data, wart)
            print(f"  ✓  Dodano spis z {data}: {wart} PLN")
        elif wybor == "2":
            spisy = self.db.spisy
            if not spisy:
                print("  Brak spisów.")
            else:
                print(f"\n  {'Nr':>3}  {'Data P_5A':^12}  {'Wartość P_5B':>14}")
                print("  " + "─"*34)
                for i, s in enumerate(spisy, 1):
                    print(f"  {i:>3}  {s.get('P_5A',''):^12}  {s.get('P_5B','0.00'):>14}")
        elif wybor == "3":
            try:
                nr = int(input("  Nr spisu do usunięcia: ").strip()) - 1
            except ValueError:
                print("  ⚠  Podaj numer.")
                return
            if self.db.usun_spis(nr):
                print("  ✓  Spis usunięty.")
            else:
                print("  ⚠  Nie znaleziono spisu.")

    # ── Generator JPK_PKPIR(3) ───────────────────────────────────────────────

    def _generuj_jpk(self):
        print("\n── Generator JPK_PKPIR(3) ───────────────────────────────")
        p = self.db.podatnik
        if not p.get("nip"):
            print("  ⚠  Uzupełnij dane podatnika (opcja 7).")
            return
        if p.get("typ", "1") == "1" and not (p.get("imie") and p.get("nazwisko") and p.get("data_urodzenia")):
            print("  ⚠  Uzupełnij imię, nazwisko i datę urodzenia (opcja 7).")
            return
        if p.get("typ") == "2" and not p.get("pelna_nazwa"):
            print("  ⚠  Uzupełnij pełną nazwę firmy (opcja 7).")
            return

        rok     = input("  Rok podatkowy [2026]: ").strip() or "2026"
        data_od = input_date("  Data Od", f"{rok}-01-01")
        data_do = input_date("  Data Do", f"{rok}-12-31")

        print("  Cel złożenia: 0=na żądanie  1=pierwsze złożenie  2=korekta")
        cel_raw = input("  Wybór [1]: ").strip() or "1"
        try:
            cel = int(cel_raw)
            if cel not in (0, 1, 2):
                raise ValueError
        except ValueError:
            print("  ⚠  Nieprawidłowy cel. Przyjęto: 1")
            cel = 1

        wpisy = [w for w in self.db.wpisy
                 if data_od <= str(w.get("K_2","")) <= data_do]
        if not wpisy:
            print(f"  ⚠  Brak wpisów w okresie {data_od}–{data_do}.")
            return

        print("\n── Węzeł PKPIRInfo – dane roczne ────────────────────────")
        p1 = fmt(input_dec("  P_1 Spis z natury na POCZĄTEK roku"))
        p2 = fmt(input_dec("  P_2 Spis z natury na KONIEC roku"))

        s = self.db.sumy_okresu(wpisy)
        kup_auto = fmt(dec(s["K_10"]) + dec(s["K_11"]) + dec(s["K_14"]) + dec(s["K_15"]))
        print(f"  (Auto KUP z wpisów: {kup_auto})")
        p3 = fmt(input_dec("  P_3 Razem koszty uzysk. przychodu", dec(kup_auto)))
        dochod_auto = fmt(dec(s["K_9"]) - dec(p3))
        p4 = fmt(input_dec("  P_4 Dochód w roku podatkowym", dec(dochod_auto)))

        info = {"P_1": p1, "P_2": p2, "P_3": p3, "P_4": p4}

        gen = JPKGenerator(p, wpisy, self.db.spisy, info, data_od, data_do, cel)
        xml_str = gen.generuj()

        nazwa = f"JPK_PKPIR_{data_od}_{data_do}.xml"
        with open(nazwa, "w", encoding="utf-8") as f:
            f.write(xml_str)
        print(f"\n  ✓  Plik wygenerowany: {nazwa}")
        print(f"     Wpisów:  {len(wpisy)}")
        print(f"     Rozmiar: {os.path.getsize(nazwa):,} B")
        print("\n  Walidacja przed wysyłką: https://e-dokumenty.mf.gov.pl")

    def _wyjscie(self):
        print("\n  Do widzenia!\n")
        sys.exit(0)


# ─── Generator XML JPK_PKPIR(3) ───────────────────────────────────────────────
# Struktura wg broszury MF, październik 2025:
#   JPK → Naglowek / Podmiot1 / PKPIRInfo / PKPIRSpis* / PKPIRWiersz* / PKPIRCtrl

NS     = "http://crd.gov.pl/wzor/2023/09/13/13287/"
NS_XSI = "http://www.w3.org/2001/XMLSchema-instance"
SCHEMA_LOC = (
    "http://crd.gov.pl/wzor/2023/09/13/13287/ "
    "http://crd.gov.pl/wzor/2023/09/13/13287/schemat.xsd"
)


class JPKGenerator:

    def __init__(self, podatnik: dict, wpisy: list, spisy: list,
                 info: dict, data_od: str, data_do: str, cel: int = 1):
        self.p       = podatnik
        self.wpisy   = wpisy
        self.spisy   = spisy
        self.info    = info
        self.data_od = data_od
        self.data_do = data_do
        self.cel     = cel

    def _el(self, parent, tag: str, text=None, **attr) -> ET.Element:
        el = ET.SubElement(parent, f"{{{NS}}}{tag}", **attr)
        if text is not None:
            el.text = str(text)
        return el

    def _kwota(self, parent, tag: str, val):
        """Dodaje element kwotowy tylko gdy wartość != 0."""
        d = dec(val)
        if d != Decimal("0.00"):
            self._el(parent, tag, fmt(d))

    def generuj(self) -> str:
        ET.register_namespace("", NS)
        ET.register_namespace("xsi", NS_XSI)
        root = ET.Element(
            f"{{{NS}}}JPK",
            {f"{{{NS_XSI}}}schemaLocation": SCHEMA_LOC}
        )
        self._naglowek(root)
        self._podmiot(root)
        self._pkpir_info(root)
        self._pkpir_spisy(root)
        self._pkpir_wiersze(root)
        self._pkpir_ctrl(root)

        raw    = ET.tostring(root, encoding="unicode", xml_declaration=False)
        pretty = minidom.parseString(
            '<?xml version="1.0" encoding="UTF-8"?>' + raw
        ).toprettyxml(indent="  ", encoding=None)
        linie = pretty.split("\n")
        if len(linie) > 1 and linie[0].startswith("<?xml") and linie[1].startswith("<?xml"):
            linie = linie[1:]
        return "\n".join(linie)

    # ── Naglowek ─────────────────────────────────────────────────────────────
    # Pola: KodFormularza (atryb. kodSystemowy, wersjaSchemy),
    #       WariantFormularza, CelZlozenia, DataWytworzeniaJPK,
    #       DataOd, DataDo, KodUrzedu
    # BRAK DomyslnyKodWaluty – nie ma go w schemacie JPK_PKPIR(3)

    def _naglowek(self, root):
        nag = self._el(root, "Naglowek")
        self._el(nag, "KodFormularza",
                 "JPK_PKPIR",
                 kodSystemowy="JPK_PKPIR (3)",
                 wersjaSchemy="1-0")
        self._el(nag, "WariantFormularza", "3")
        # CelZlozenia: 0=na żądanie, 1=pierwsze złożenie, 2=korekta
        self._el(nag, "CelZlozenia", str(self.cel))
        self._el(nag, "DataWytworzeniaJPK",
                 datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
        self._el(nag, "DataOd", self.data_od)
        self._el(nag, "DataDo", self.data_do)
        self._el(nag, "KodUrzedu", self.p.get("urzad", "0000"))

    # ── Podmiot1 ─────────────────────────────────────────────────────────────
    # rola="Podatnik" (stały atrybut)
    # OsobaFizyczna:    NIP, ImiePierwsze, Nazwisko, DataUrodzenia [Email] [Telefon]
    # OsobaNiefizyczna: NIP, PelnaNazwa [Email] [Telefon]
    # [Kasowy_PIT] – opcjonalne, wartość "1"

    def _podmiot(self, root):
        pod = self._el(root, "Podmiot1", rola="Podatnik")
        nip = self.p.get("nip", "").replace("-","").replace(" ","")

        if self.p.get("typ", "1") == "1":
            of = self._el(pod, "OsobaFizyczna")
            self._el(of, "NIP", nip)
            self._el(of, "ImiePierwsze",  self.p.get("imie","")[:30])
            self._el(of, "Nazwisko",      self.p.get("nazwisko","")[:81])
            self._el(of, "DataUrodzenia", self.p.get("data_urodzenia",""))
            if self.p.get("email"):
                self._el(of, "Email",   self.p["email"][:255])
            if self.p.get("telefon"):
                self._el(of, "Telefon", self.p["telefon"][:16])
        else:
            on = self._el(pod, "OsobaNiefizyczna")
            self._el(on, "NIP",        nip)
            self._el(on, "PelnaNazwa", self.p.get("pelna_nazwa","")[:240])
            if self.p.get("email"):
                self._el(on, "Email",   self.p["email"][:255])
            if self.p.get("telefon"):
                self._el(on, "Telefon", self.p["telefon"][:16])

        if self.p.get("kasowy_pit") == "1":
            self._el(pod, "Kasowy_PIT", "1")

    # ── PKPIRInfo ─────────────────────────────────────────────────────────────
    # P_1: spis z natury – początek roku
    # P_2: spis z natury – koniec roku
    # P_3: razem koszty uzyskania przychodu
    # P_4: dochód osiągnięty w roku podatkowym

    def _pkpir_info(self, root):
        info = self._el(root, "PKPIRInfo")
        self._el(info, "P_1", fmt(dec(self.info.get("P_1","0.00"))))
        self._el(info, "P_2", fmt(dec(self.info.get("P_2","0.00"))))
        self._el(info, "P_3", fmt(dec(self.info.get("P_3","0.00"))))
        self._el(info, "P_4", fmt(dec(self.info.get("P_4","0.00"))))

    # ── PKPIRSpis ────────────────────────────────────────────────────────────
    # Opcjonalne (0..∞): P_5A (data spisu), P_5B (wartość)

    def _pkpir_spisy(self, root):
        for s in self.spisy:
            sp = self._el(root, "PKPIRSpis")
            self._el(sp, "P_5A", s.get("P_5A",""))
            self._el(sp, "P_5B", fmt(dec(s.get("P_5B","0.00"))))

    # ── PKPIRWiersz ──────────────────────────────────────────────────────────
    # Jeden element na każdy wiersz KPiR.
    # Pola wg Tabeli 8 broszury (październik 2025):
    #   K_1 (Lp), K_2 (data), K_3A (nr dowodu), K_3B (KSeF, opt.),
    #   K_4A (kod kraju, opt.), K_4B (NIP kontr., opt.),
    #   K_5A (nazwa), K_5B (adres), K_6 (opis),
    #   K_7, K_8, K_9 (przychody, opt. gdy 0),
    #   K_10, K_11 (zakupy, opt.), K_12, K_13, K_14 (koszty, opt.),
    #   K_15 (pole wolne, opt.),
    #   K_16A+K_16B (B+R, opt.), K_17 (uwagi, opt.)
    # UWAGA: K_9A, K_14A – pola utraciły funkcjonalność (rozp. 6.09.2025), pomijamy

    def _pkpir_wiersze(self, root):
        for w in self.wpisy:
            wr = self._el(root, "PKPIRWiersz")
            self._el(wr, "K_1",  str(w.get("K_1","")))
            self._el(wr, "K_2",  w.get("K_2",""))
            self._el(wr, "K_3A", str(w.get("K_3A",""))[:256])

            if w.get("K_3B"):
                self._el(wr, "K_3B", str(w["K_3B"])[:50])
            if w.get("K_4A"):
                self._el(wr, "K_4A", str(w["K_4A"])[:2].upper())
            if w.get("K_4B"):
                self._el(wr, "K_4B", str(w["K_4B"])[:50])

            self._el(wr, "K_5A", str(w.get("K_5A",""))[:256])
            self._el(wr, "K_5B", str(w.get("K_5B",""))[:256])
            self._el(wr, "K_6",  str(w.get("K_6",""))[:256])

            self._kwota(wr, "K_7",  w.get("K_7",  "0.00"))
            self._kwota(wr, "K_8",  w.get("K_8",  "0.00"))
            self._kwota(wr, "K_9",  w.get("K_9",  "0.00"))
            self._kwota(wr, "K_10", w.get("K_10", "0.00"))
            self._kwota(wr, "K_11", w.get("K_11", "0.00"))
            self._kwota(wr, "K_12", w.get("K_12", "0.00"))
            self._kwota(wr, "K_13", w.get("K_13", "0.00"))
            self._kwota(wr, "K_14", w.get("K_14", "0.00"))
            self._kwota(wr, "K_15", w.get("K_15", "0.00"))

            if w.get("K_16A"):
                self._el(wr, "K_16A", str(w["K_16A"])[:256])
                self._kwota(wr, "K_16B", w.get("K_16B","0.00"))

            if w.get("K_17"):
                self._el(wr, "K_17", str(w["K_17"])[:256])

    # ── PKPIRCtrl ────────────────────────────────────────────────────────────
    # LiczbaWierszy: łączna liczba wierszy PKPIRWiersz
    # SumaPrzychodow: suma kolumny K_9 (razem przychód)
    # SumaPrzychodow2 (K_9A) – pole utraciło funkcjonalność, pomijamy

    def _pkpir_ctrl(self, root):
        suma_k9 = sum(dec(w.get("K_9","0.00")) for w in self.wpisy)
        ctrl = self._el(root, "PKPIRCtrl")
        self._el(ctrl, "LiczbaWierszy",  str(len(self.wpisy)))
        self._el(ctrl, "SumaPrzychodow", fmt(suma_k9))


# ─── Punkt wejścia ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = Aplikacja()
    app.run()
