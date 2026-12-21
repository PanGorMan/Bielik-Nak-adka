import tkinter as tk
import requests
import threading
from pathlib import Path
from datetime import datetime, timedelta
import time
import konfiguracje
import csv
import json
import os
import sqlite3
import hashlib
import secrets
from tkinter import ttk

# ==== wartości ogólne
aktualny_uzytkownik = None
aktualna_rozmowa = None
ladowanie = False
animacja_index = 0
animacje = {
    "animacja_1": ["|", "/", "-", "\\", "|", "/", "-", "\\"],
    "animacja_2": ["˂", "˄", "˃", "˅"],
    "animacja_3": ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"],
    "animacja_4": ["⠁", "⠂", "⠄", "⠂"],
    "animacja_5": ["⠈", "⠐", "⠠", "⢀", "⠄", "⠂"],
    "animacja_6": [". ", ".. ", "..."],
    "animacja_7": ["●○○", "○●○", "○○●"],
    "animacja_8": ["◢", "◣", "◤", "◥"]
}

# ==== definicje

def uruchom_animacje():
    if ladowanie == True :
        global animacja_index

        if not ladowanie:
            return

        rozmowa.config(state="normal")
        rozmowa.delete("end-2c", "end-1c")

        rozmowa.insert(
            tk.END,
            animacje[konfiguracje.wybor_animacji][animacja_index]
        )

        rozmowa.see(tk.END)
        rozmowa.config(state="disabled")

        animacja_index += 1

        if animacja_index >= len(animacje[konfiguracje.wybor_animacji]):
            animacja_index = 0

        okno.after(100, uruchom_animacje)

def wyslij():

    global aktualna_rozmowa, ladowanie

    if aktualna_rozmowa is None:
        print("Nie wybrano rozmowy")
        return

    tekst = pole_wiadomosci.get()

    if not tekst:
        return

    rozmowa.config(state="normal")

    rozmowa.insert(
        tk.END,
        "\nTy: " + tekst + "\n\n"
    )

    ladowanie = True

    uruchom_animacje()

    with open(aktualna_rozmowa, "a", encoding="utf-8") as plik:
        plik.write("\nTy: " + tekst + "\n\n")
        rozmowa.see(tk.END)

    rozmowa.config(state="disabled")

    pole_wiadomosci.delete(0, tk.END)

    threading.Thread(
        target=zapytaj_bielika,
        args=(tekst,),
        daemon=True
    ).start()

def zapytaj_bielika(tekst):


    def rozpocznij_odpowiedz():
        
        global ladowanie

        ladowanie = False

        rozmowa.config(state="normal")
        rozmowa.delete("end-2c", "end-1c")
        rozmowa.insert(tk.END, "\nBielik: ")
        rozmowa.config(state="disabled")

    def pokaz_fragment(fragment):
        rozmowa.config(state="normal")
        rozmowa.insert(tk.END, fragment)
        rozmowa.see(tk.END)
        rozmowa.config(state="disabled")
    
    model = "bielik-michal"

    godzina = datetime.now().strftime("%H:%M:%S")

    start = time.perf_counter()

    fragmenty = []

    if czy_podaje_szybkie_odpowiedzi.get():
        limit_tokenow = 150
        temperatura = 0.5
    else:
        limit_tokenow = 2048
        temperatura = 0.7
    
    try:
        odpowiedz = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": tekst,
                "stream": True,
                "options": {
                    "num_predict": limit_tokenow,
                    "temperature": temperatura
                }
            },
            stream=True
        )

        odpowiedz.raise_for_status()

        okno.after(0, rozpocznij_odpowiedz)

        for linia in odpowiedz.iter_lines():
            if not linia:
                continue

            dane = json.loads(linia)

            if "error" in dane:
                raise RuntimeError(dane["error"])

            fragment = dane.get("response", "")

            fragmenty.append(fragment)

            okno.after(
                0,
                lambda fragment=fragment: pokaz_fragment(fragment)
            )

        tekst_bielika = "".join(fragmenty)

    except Exception as e:
        tekst_bielika = f"BŁĄD: {e}"

    czas = time.perf_counter() - start
    
    okno.after(
        0,
        lambda: pokaz_odpowiedz(
            tekst_bielika,
            godzina,
            czas,
            model,
            czy_z_pamięci_checkbox,
            czy_szuka_z_bazy,
            czy_szuka_online
        )
    )

def wczytaj_rozmowe(plik):

    with open(plik, "r", encoding="utf-8") as f:
        zawartosc = f.read()

    rozmowa.config(state="normal")

    rozmowa.delete("1.0", tk.END)
    rozmowa.insert(tk.END, zawartosc)

    rozmowa.config(state="disabled")

    print(zawartosc)

def pokaz_rozmowy():
    for plik in folder.iterdir():
        if plik.suffix == ".txt":

            przycisk = tk.Button(
                lewe_menu,
                text=plik.stem,
                command=lambda nazwa=plik.stem: wczytaj_rozmowe(nazwa)
            )

            przycisk.pack(fill="x")

def pokaz_odpowiedz(
    tekst,
    godzina,
    czas,
    model,
    czy_z_pamięci,
    z_bazy,
    czy_online
):  
    
    rozmowa.config(state="normal")
    
    dodatkowe_info = (
    f"godzina: {godzina} | "
    f"czas: {czas:.2f} | "
    f"model: {model} | "
    f"pamięć: {czy_z_pamięci.get()} | "
    f"baza: {z_bazy.get()} | "
    f"online: {czy_online.get()}\n"
)

    if dodatkowe_info_w_konwersacji.get():
        rozmowa.insert(tk.END, "\n" + dodatkowe_info)
        rozmowa.see(tk.END)


    #rozmowa.insert(tk.END,"\nBielik: " + tekst + "\n\n")
    rozmowa.delete("end-2c", "end-1c")

    with open(aktualna_rozmowa, "a", encoding="utf-8") as plik:
        plik.write("\nBielik: " + tekst + "\n")
        plik.write(dodatkowe_info)

    rozmowa.config(state="disabled")

    Godzina.config(text="Godzina: " + godzina)
    Czas.config(text=f"Czas: {czas:.2f} s")
    Model.config(text="Model: " + model)



    status_online.config(text="")


    if czy_szuka_online.get():
        try:
            requests.get(
                "https://www." + konfiguracje.wyszukiwarka + ".com",
                timeout=5
            )
            status_online.config(text="wyszukiwanie: online")
        except:
            status_online.config(text="wyszukiwanie: offline")
    else:
        status_online.config(text="wyszukiwanie: offline")

    if czy_z_pamięci == True:
        status_online.config(text="wyszukiwanie: offline")
    else:
        status_online.config(text="wyszukiwanie: offline")

def aktualizacja_bazy_danych():

    def aktualizuj_foldery(folder, zasob, czy_folder=False):

        if not folder.is_dir():
            print(f"Nie znaleziono folderu: {folder}")
            return

        kursor.execute("""
            UPDATE Zasoby
            SET Czy_w_plikach = 0
            WHERE Typ = ? AND Systemowy = 0
        """, (zasob,))

        for plik in folder.iterdir():

            if czy_folder:
                if not plik.is_dir():
                    continue
            else:
                if not plik.is_file():
                    continue

            nazwa = plik.name
            lokalizacja = str(plik)

            czas = plik.stat().st_ctime
            data_utworzenia = datetime.fromtimestamp(czas).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            # Sprawdź, czy zasób już istnieje
            kursor.execute("""
                SELECT ID
                FROM Zasoby
                WHERE Lokalizacja = ? AND Typ = ?
            """, (lokalizacja, zasob))

            wynik = kursor.fetchone()

            if wynik:

                # Wpis istnieje — oznaczamy go jako znaleziony
                kursor.execute("""
                    UPDATE Zasoby
                    SET Czy_w_plikach = 1
                    WHERE Lokalizacja = ? AND Typ = ?
                """, (lokalizacja, zasob))

            else:

                # Wpis nie istnieje — dodajemy nowy
                kursor.execute("""
                    INSERT INTO Zasoby
                    (Nazwa, Typ, Data, Wlasciciel, Prywatny,
                     Dostep, Lokalizacja, Czy_w_plikach, Systemowy)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (nazwa,zasob,data_utworzenia,None,0,None,lokalizacja,1,0))

    # Połączenie z nową bazą
    polaczenie = sqlite3.connect(
        Path(__file__).parent / "baza_systemowa.db"
    )

    polaczenie.execute("PRAGMA foreign_keys = ON")
    kursor = polaczenie.cursor()

    try:

        # Datasety
        aktualizuj_foldery(Path("Dataset"), "dataset", True)

        # Baza danych
        aktualizuj_foldery(Path("BazaDanych"), "BazaDanych", False)

        # Logi
        aktualizuj_foldery(Path("logi"), "logi", False)

        # Zapisy rozmów
        aktualizuj_foldery(Path("Zapis_konwersacji"), "zapis_rozmowy", False)

        polaczenie.commit()

    except Exception as e:
        polaczenie.rollback()
        print(f"Błąd aktualizacji bazy: {e}")

    finally:
        polaczenie.close()

# ===== OKNO OPCJI PROGRAMU =====

def opcje_programu():

    global dodatkowe_info_w_konwersacji

    okno_opcji = tk.Toplevel(okno)
    okno_opcji.title("Opcje programu")
    okno_opcji.geometry("400x300")
    okno_opcji.configure(bg=konfiguracje.kolor_tla)

    napis = tk.Label(
        okno_opcji,
        text="wybor preferowanej przeglądarki",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle
    )

    napis.pack()

    wybor_animacji = tk.StringVar(value=konfiguracje.wybor_animacji)
    wybor_przeglądarki = tk.StringVar(value=konfiguracje.wyszukiwarka)
    ekran_powitalny = tk.BooleanVar(value=True)

    wybor_wyszukiwarki = tk.OptionMenu(
        okno_opcji,
        wybor_przeglądarki,
        "google",
        "Bing",
        "Brave",
        "DuckDuckGo",
        "SearXNG"
    )

    wybor_wyszukiwarki.pack()

    dodatkowe_info_pytanie = tk.Checkbutton(
        okno_opcji,
        text="zapis dodatkowych informacji przy rozmowie",
        variable=dodatkowe_info_w_konwersacji,
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle,
        selectcolor="black"
    )

    wybor_animacji_ladowania_napis = tk.Label(
        okno_opcji,
        text="wybor animacji dla ladowania",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle
    )

    wybor_animacji_ladowania_napis.pack()


    animacje = {
        "animacja_1": ["|", "/", "-", "\\", "|", "/", "-", "\\"],
        "animacja_2": ["˂", "˄", "˃", "˅"],
        "animacja_3": ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"],
        "animacja_4": ["⠁", "⠂", "⠄", "⠂"],
        "animacja_5": ["⠈", "⠐", "⠠", "⢀", "⠄", "⠂"],
        "animacja_6": [". ", ".. ", "..."],
        "animacja_7": ["●○○", "○●○", "○○●"],
        "animacja_8": ["◢", "◣", "◤", "◥"]
    }

    wybor_animacji_ladowania = tk.OptionMenu(
        okno_opcji,
        wybor_animacji,
        *animacje.keys()
    )

    wybor_animacji_ladowania.pack()

    dodatkowe_info_pytanie.pack()

    ekran_powitalny_pytanie = tk.Checkbutton(
        okno_opcji,
        text="ekran powitalny",
        variable=ekran_powitalny,
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle,
        selectcolor="black"
    )

    ekran_powitalny_pytanie.pack()

    Podkreslanie_fragmentow = tk.Checkbutton(
        okno_opcji,
        text="Podkreslanie ważnych fragmentów",
        variable=ekran_powitalny,
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle,
        selectcolor="black"
    )

    Podkreslanie_fragmentow.pack()

    def zapisz_ustawienia_programu():

        nowa_wyszukiwarka = wybor_przeglądarki.get()
        nowa_animacja = wybor_animacji.get()

        nowa_dodatkowe_info_w_konwersacji = dodatkowe_info_w_konwersacji.get()
        nowy_ekran_powitalny = ekran_powitalny.get()

        konfiguracje.wyszukiwarka = nowa_wyszukiwarka
        konfiguracje.wybor_animacji = nowa_animacja

        sciezka = Path(__file__).parent / "konfiguracje.py"

        with open(sciezka, "r", encoding="utf-8") as plik:
            linie = plik.readlines()

        for i, linia in enumerate(linie):
            if linia.startswith("wyszukiwarka ="):
                linie[i] = f'wyszukiwarka = "{nowa_wyszukiwarka}"\n'
                break

        for i, linia in enumerate(linie):
            if linia.startswith("wypisywanie_dodatkowych_informacji ="):
                linie[i] = f'wypisywanie_dodatkowych_informacji = {nowa_dodatkowe_info_w_konwersacji}\n'
                break

        for i, linia in enumerate(linie):
            if linia.startswith("Ekran_powitalny ="):
                linie[i] = f'Ekran_powitalny = {nowy_ekran_powitalny}\n'
                break

        for i, linia in enumerate(linie):
            if linia.startswith("wybor_animacji ="):
                linie[i] = f'wybor_animacji = "{nowa_animacja}"\n'
                break
                
        with open(sciezka, "w", encoding="utf-8") as plik:
            plik.writelines(linie)

        okno_opcji.destroy()

    tk.Button(
        okno_opcji,
        text="Zapisz ustawienia",
        command=zapisz_ustawienia_programu
    ).pack()



def baza_danych(nazwa_konwersacji=None):

    okno_opcji = tk.Toplevel(okno)
    okno_opcji.title("BazaDanych")
    okno_opcji.geometry("800x600")
    okno_opcji.configure(bg=konfiguracje.kolor_tla)

    def baza_danych_przycisk_zapis():
        print("Zapisano!")

    def baza_danych_przycisk_anuluj():
        okno_opcji.destroy()

    # Górny pasek
    pasek = tk.Frame(okno_opcji)
    pasek.pack(fill="x")

    # Główna zawartość
    ekran = tk.Frame(okno_opcji)
    ekran.pack(fill="both", expand=True)

    # Dolny pasek
    pasek_dolny = tk.Frame(okno_opcji)
    pasek_dolny.pack(fill="x", side="bottom")

    pasek_operacji = tk.Frame(okno_opcji)
    pasek_operacji.pack(fill="x", side="bottom")

    # Wyświetlanie modeli
    def pokaz_modele():
        for widget in ekran.winfo_children():
            widget.destroy()

    def pokaz_uzytkownikow():

        for widget in ekran.winfo_children():
            widget.destroy()

        for widget in pasek_operacji.winfo_children():
            widget.destroy()

        def nowy_uzytkownik():

            # Tutaj później otworzymy formularz dodawania

            polaczenie = sqlite3.connect(
                Path(__file__).parent / "baza_systemowa.db"
            )

            kursor = polaczenie.cursor()

            # Przykładowe dodanie użytkownika
            kursor.execute("""
                INSERT INTO Uzytkownicy (Nazwa, Ranga)
                VALUES (?, ?)
            """, ("test", "User"))

            polaczenie.commit()
            polaczenie.close()

            pokaz_uzytkownikow()

        def usun_uzytkownika():

            wybor = lista_uzytkownikow.curselection()

            if not wybor:
                return

            ID = uzytkownicy[wybor[0]][0]

            polaczenie = sqlite3.connect(
                Path(__file__).parent / "baza_systemowa.db"
            )

            kursor = polaczenie.cursor()

            ID, nazwa, ranga, data, systemowy = uzytkownicy[wybor[0]]

            if systemowy == 1:
                print("Nie można usunąć użytkownika systemowego!")
                return

            kursor.execute("""
                DELETE FROM Uzytkownicy
                WHERE ID = ?
            """, (ID,))

            polaczenie.commit()
            polaczenie.close()

            pokaz_uzytkownikow()

        for widget in ekran.winfo_children():
            widget.destroy()

        lewy_panel = tk.Frame(ekran)
        lewy_panel.pack(side="left", fill="y")

        prawy_panel = tk.Frame(ekran)
        prawy_panel.pack(side="left", fill="both", expand=True)

        lista_uzytkownikow = tk.Listbox(lewy_panel, width=30)
        lista_uzytkownikow.pack(fill="both", expand=True)

        podglad = tk.Text(prawy_panel)
        podglad.pack(fill="both", expand=True)

        polaczenie = sqlite3.connect(
            Path(__file__).parent / "baza_systemowa.db"
        )
        kursor = polaczenie.cursor()

        kursor.execute("""
            SELECT ID, Nazwa, Ranga, Data, Systemowy
            FROM Uzytkownicy
            ORDER BY ID
        """)

        uzytkownicy = kursor.fetchall()
        polaczenie.close()

        for ID, nazwa, ranga, data, systemowy in uzytkownicy:
            lista_uzytkownikow.insert(tk.END, nazwa)

        def pokaz_dane(event):

            wybor = lista_uzytkownikow.curselection()

            if not wybor:
                return

            ID, nazwa, ranga, data, systemowy = uzytkownicy[wybor[0]]

            podglad.delete("1.0", tk.END)

            podglad.insert(tk.END, f"ID: {ID}\n")
            podglad.insert(tk.END, f"Nazwa: {nazwa}\n")
            podglad.insert(tk.END, f"Ranga: {ranga}\n")
            podglad.insert(tk.END, f"Data utworzenia: {data}\n")

        lista_uzytkownikow.bind(
            "<<ListboxSelect>>",
            pokaz_dane
        )

        tk.Button(
            pasek_operacji,
            text="Nowy",
            command=nowy_uzytkownik
        ).pack(side="left", padx=5, pady=5)

        tk.Button(
            pasek_operacji,
            text="Usuń",
            command=usun_uzytkownika
        ).pack(side="left", padx=5, pady=5)

    # Wyświetlanie datasetów
    def pokaz_baza_danych():
        for widget in ekran.winfo_children():
            widget.destroy()

        sciezka = Path(__file__).parent

        # Lewy panel
        lewy_panel = tk.Frame(ekran)
        lewy_panel.pack(side="left", fill="y")

        # Prawy panel
        prawy_panel = tk.Frame(ekran)
        prawy_panel.pack(side="left", fill="both", expand=True)

        # Lista baz danych
        lista_baz_danych = tk.Listbox(lewy_panel, width=30)
        lista_baz_danych.pack(fill="both", expand=True)

        # Miejsce na podgląd bazy
        podglad_bazy = tk.Text(prawy_panel)
        podglad_bazy.pack(fill="both", expand=True)


        def pokaz_wiadomosc(event):

            wybor = lista_baz_danych.curselection()

            if wybor:
                nazwa_pliku = lista_baz_danych.get(wybor[0])
                sciezka_do_pliku = os.path.join(sciezka, nazwa_pliku)
                informacje = os.stat(sciezka_do_pliku)
                podglad_bazy.delete("1.0", tk.END)
                podglad_bazy.insert(tk.END, "Nazwa pliku:" + nazwa_pliku + "\n" + sciezka_do_pliku + "\n")
                podglad_bazy.insert(tk.END, f"Rozmiar: {informacje.st_size} bajtów\n")
                # Konwersja znaczników czasu na czytelny format
                podglad_bazy.insert(tk.END, f"Ostatnia modyfikacja: {datetime.fromtimestamp(informacje.st_mtime).strftime("%Y-%m-%d %H:%M:%S")}\n")
                podglad_bazy.insert(tk.END, f"Ostatni dostęp: {datetime.fromtimestamp(informacje.st_atime)}\n")
                podglad_bazy.insert(tk.END, f"Utworzono : {datetime.fromtimestamp(informacje.st_ctime)}\n")
                podglad_bazy.insert(tk.END, "===================\nZawartość pliku:")


        lista_baz_danych.bind("<<ListboxSelect>>", pokaz_wiadomosc)

        for plik in sciezka.glob("*.db"):
            lista_baz_danych.insert(tk.END, plik.name)

    def pokaz_logi_systemowe():
        for widget in ekran.winfo_children():
            widget.destroy()

        sciezka = "logi"

        lista_logow = tk.Listbox(ekran)
        lista_logow.pack(fill="both", expand=True)

        for plik in os.listdir(sciezka):
            if plik.endswith(".txt"):
                lista_logow.insert(tk.END, plik)

    def pokaz_zapis_rozmowy():

        sciezka = "Zapis_konwersacji"

        for widget in ekran.winfo_children():
            widget.destroy()

        lewy_panel_pokaz_zapis_rozmowy = tk.Frame(ekran)
        lewy_panel_pokaz_zapis_rozmowy.pack(side="left", fill="y")

        prawy_panel = tk.Frame(ekran)
        prawy_panel.pack(side="left", fill="both", expand=True)

        podglad = tk.Text(prawy_panel)
        podglad.pack(fill="both", expand=True)

        lista_rozmow = tk.Listbox(lewy_panel_pokaz_zapis_rozmowy, width=30)
        lista_rozmow.pack(fill="both", expand=True)

        def pokaz_wiadomosc(event):

            wybor = lista_rozmow.curselection()

            if wybor:
                nazwa_pliku = lista_rozmow.get(wybor[0])
                sciezka_do_pliku = os.path.join(sciezka, nazwa_pliku)
                informacje = os.stat(sciezka_do_pliku)
                podglad.delete("1.0", tk.END)
                podglad.insert(tk.END, "Nazwa pliku:" + nazwa_pliku + "\n" + sciezka_do_pliku + "\n")
                podglad.insert(tk.END, f"Rozmiar: {informacje.st_size} bajtów\n")
                # Konwersja znaczników czasu na czytelny format
                podglad.insert(tk.END, f"Ostatnia modyfikacja: {datetime.fromtimestamp(informacje.st_mtime).strftime("%Y-%m-%d %H:%M:%S")}\n")
                podglad.insert(tk.END, f"Ostatni dostęp: {datetime.fromtimestamp(informacje.st_atime)}\n")
                podglad.insert(tk.END, f"Utworzono : {datetime.fromtimestamp(informacje.st_ctime)}\n")
                podglad.insert(tk.END, "===================\nZawartość pliku:")
                with open(sciezka_do_pliku, "r", encoding="utf-8") as f:
                    zawartosc = f.read()
                podglad.insert(tk.END, zawartosc)


        lista_rozmow.bind("<<ListboxSelect>>", pokaz_wiadomosc)

        for plik in os.listdir(sciezka):
            if plik.endswith(".txt"):
                lista_rozmow.insert(tk.END, plik)

                if nazwa_konwersacji and plik == nazwa_konwersacji + ".txt":
                    indeks = lista_rozmow.size() - 1
                    lista_rozmow.selection_set(indeks)
                    lista_rozmow.activate(indeks)
                    lista_rozmow.event_generate("<<ListboxSelect>>")

    def pokaz_datasety():

        for widget in ekran.winfo_children():
            widget.destroy()

        sciezka = "dataset"

        lista_datasetow = tk.Listbox(ekran)
        lista_datasetow.pack(fill="both", expand=True)

        for folder, podfoldery, pliki in os.walk(sciezka):

            # Pomijamy folder główny
            if folder == sciezka:
                continue

            nazwa_folderu = os.path.basename(folder)

            lista_datasetow.insert(tk.END, nazwa_folderu + "")

            for plik in pliki:
                if plik != pliki[-1]:
                    lista_datasetow.insert(tk.END, "├" + plik)
                else:
                    lista_datasetow.insert(tk.END, "└" + plik)

    # Przyciski górne
    tk.Button(
        pasek,
        text="Użytkownicy",
        command=pokaz_uzytkownikow
    ).pack(side="left")

    tk.Button(
        pasek,
        text="Modele",
        command=pokaz_modele
    ).pack(side="left")

    tk.Button(
        pasek,
        text="Datasety",
        command=pokaz_datasety
    ).pack(side="left")

    tk.Button(
        pasek,
        text="Baza_danych",
        command=pokaz_baza_danych
    ).pack(side="left")

    tk.Button(
        pasek,
        text="logi systemowe",
        command=pokaz_logi_systemowe
    ).pack(side="left")

    tk.Button(
        pasek,
        text="zapis_rozmowy",
        command=pokaz_zapis_rozmowy
    ).pack(side="left")

    # Przyciski dolne
    tk.Button(
        pasek_dolny,
        text="Zapisz",
        command=baza_danych_przycisk_zapis
    ).pack(side="right", padx=5, pady=5)

    tk.Button(
        pasek_dolny,
        text="Anuluj",
        command=baza_danych_przycisk_anuluj
    ).pack(side="right", padx=5, pady=5)

    if nazwa_konwersacji:
        pokaz_zapis_rozmowy()

# ===== GŁÓWNY EKRAN =====

okno = tk.Tk()
okno.withdraw()

dodatkowe_info_w_konwersacji = tk.BooleanVar(value=True)

okno.title("Bielik")
okno.geometry("800x600")
okno.configure(bg=konfiguracje.kolor_tla)


# ===== MENU GÓRA =====

menu = tk.Menu(
    okno,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)


# ===== KONFIGURACJE KONWERSACJI =====

# --- operowanie na nowym txt
def nowa_rozmowa():

    okno_opcji = tk.Toplevel(okno)
    okno_opcji.title("Nowa konwersacja")
    okno_opcji.geometry("200x150")
    okno_opcji.configure(bg=konfiguracje.kolor_tla)

    napis = tk.Label(
        okno_opcji,
        text="Jak nazwać konwersacje?",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle
    )

    napis.pack()

    pole = tk.Entry(okno_opcji)
    pole.pack()

    folder = Path(__file__).parent / "Zapis_konwersacji"

    def zapisz_nowy_plik():

        global aktualna_rozmowa

        wartosc = pole.get()

        for plik in folder.iterdir():
            if plik.stem == wartosc:
                print("taki plik już istnieje:", plik)
                return

        sciezka = folder / f"{wartosc}.txt"
        sciezka.touch()

        aktualna_rozmowa = sciezka

        okno_opcji.destroy()

    tk.Button(
        okno_opcji,
        text="Zapisz nazwę",
        command=zapisz_nowy_plik
    ).pack()

# --- 

game_menu = tk.Menu(
    menu,
    tearoff=0
)

game_menu.add_command(
    label="Nowa konwersacja",
    command=nowa_rozmowa
)

game_menu.add_command(
    label="Nowa konwersacja bez zapisu",
    command=nowa_rozmowa
)

game_menu.add_command(
    label="Zapisz i wyjdź",
    command=okno.destroy
)

menu.add_cascade(
    label="Konwersacja",
    menu=game_menu
)


# ----------

opcje_menu = tk.Menu(
    menu,
    tearoff=0
)

menu.add_cascade(
    label="Opcje",
    menu=opcje_menu
)

opcje_menu.add_command(
    label="Opcje programu",
    command=opcje_programu
)

opcje_menu.add_command(
    label="Baza Wiedzy",
    command=baza_danych
)

okno.config(menu=menu)


# ----------

def okno_pomocy ():
    
    okno_pomocy = tk.Toplevel(okno)
    okno_pomocy.title("Pomoc")
    okno_pomocy.geometry("400x300")
    okno_pomocy.configure(bg=konfiguracje.kolor_tla)

    napis = tk.Label(
        okno_pomocy,
        text="Nawet ja nie wiem co tu się odwala - twórca progrmu :)",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle
    )

    napis.pack(anchor="nw")

menu.add_command(
    label="Pomoc",
    command=okno_pomocy

)



# ==== GŁÓWNY PANEL ====



glowny_panel = tk.PanedWindow(
    okno,
    orient="horizontal",
    sashwidth=6,
    sashrelief="raised",
    bg="gray"
)

glowny_panel.pack(fill="both", expand=True)



glowny_panel.pack(
    fill="both",
    expand=True
)


# ==== UKŁAD 20% / 60% / 20% ====

glowny_panel.grid_columnconfigure(
    0,
    weight=2,
    uniform="kolumny",
    minsize=0
)

glowny_panel.grid_columnconfigure(
    1,
    weight=6,
    uniform="kolumny",
    minsize=0
)

glowny_panel.grid_columnconfigure(
    2,
    weight=2,
    uniform="kolumny",
    minsize=0
)

glowny_panel.grid_rowconfigure(
    0,
    weight=1,
    uniform="kolumny",
    minsize=0
)


# ==== LEWE MENU - 20% ====

wybrana_sciezka = None
folder = Path(__file__).parent / "Zapis_konwersacji"


def kliknieta_rozmowa(sciezka):
    global aktualna_rozmowa

    aktualna_rozmowa = sciezka

    wczytaj_rozmowe(aktualna_rozmowa)

    print("Aktualna rozmowa:", aktualna_rozmowa)

def pokaz_menu_konwersacji(event):
    global wybrana_sciezka , przycisk

    przycisk = event.widget
    nazwa = przycisk["text"]
    wybrana_sciezka = folder / f"{nazwa}.txt"

    menu_konwersacji.tk_popup(event.x_root, event.y_root)
    menu_konwersacji.grab_release()


def usun_konwersacje():
    global aktualna_rozmowa

    if wybrana_sciezka and wybrana_sciezka.exists():
        os.remove(wybrana_sciezka)
        przycisk.destroy()

        if aktualna_rozmowa == wybrana_sciezka:
            aktualna_rozmowa = None
            rozmowa.config(state="normal")
            rozmowa.delete("1.0", tk.END)
            rozmowa.config(state="disabled")

def Pokarz_konwersacie_w_bazie ():
    baza_danych(wybrana_sciezka.stem)

def aktualizuj_dane_uzytkownika():

    global aktualny_uzytkownik

    polaczenie = sqlite3.connect(
        Path(__file__).parent / "baza_systemowa.db"
    )

    kursor = polaczenie.cursor()

    kursor.execute("""
        SELECT Nazwa, Ranga
        FROM Uzytkownicy
        WHERE ID = ?
    """, (aktualny_uzytkownik,))

    wynik = kursor.fetchone()
    polaczenie.close()

    if wynik:
        nazwa, ranga = wynik

        etykieta_uzytkownika.config(
            text=f"Użytkownik: {nazwa} | Ranga: {ranga}"
        )

menu_konwersacji = tk.Menu(okno, tearoff=0)


menu_konwersacji.add_command(
    label="Zmień nazwę"
)

menu_konwersacji.add_command(
    label="Usuń",
    command=usun_konwersacje
    
)

menu_konwersacji.add_command(
    label="Pokarz w bazie",
    command=Pokarz_konwersacie_w_bazie,
)


lewe_menu = tk.Frame(
    glowny_panel,
    bg=konfiguracje.kolor_tla
)

lewe_menu.grid(
    row=0,
    column=0,
    sticky="nsew"
)



lista = tk.Listbox(
    lewe_menu,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    selectbackground="gray",
    selectforeground="white"
)



folder = Path(__file__).parent / "Zapis_konwersacji"


for plik in folder.iterdir():

    if plik.suffix == ".txt":

        przycisk = tk.Button(
            lewe_menu,
            text=plik.stem,
            command=lambda sciezka=plik: kliknieta_rozmowa(sciezka)
        )

        przycisk.pack(fill="x")
        przycisk.bind("<Button-3>",pokaz_menu_konwersacji)



folder = Path(__file__).parent / "Zapis_konwersacji"

for plik in folder.iterdir():
    if plik.suffix == ".txt":
        lista.insert(tk.END, plik.stem)


# ==== PANEL ROZMOWY - 60% ====

panel_rozmowy = tk.Frame(
    glowny_panel,
    bg=konfiguracje.kolor_tla
)

panel_rozmowy.grid(
    row=0,
    column=1,
    sticky="nsew"
)


# ==== PRAWE MENU - 20% ====

prawe_menu = tk.Frame(
    glowny_panel,
    bg=konfiguracje.kolor_tla
)

prawe_menu.grid(
    row=0,
    column=2,
    sticky="nsew"
)

etykieta_uzytkownika = tk.Label(
    prawe_menu,
    text="Aktualny użytkownik: niezalogowany",
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)
etykieta_uzytkownika.pack()

Godzina = tk.Label(
    prawe_menu,
    text="Godzina :",
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)
Godzina.pack()

Czas = tk.Label(
    prawe_menu,
    text="Czas :",
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)
Czas.pack()

Model = tk.Label(
    prawe_menu,
    text="Model :",
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)
Model.pack()

status_baza = tk.Label(
    prawe_menu,
    text="Z bazy:",
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)
status_baza.pack()

status_online = tk.Label(
    prawe_menu,
    text="wyszukiwanie:",
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle
)

status_online.pack()

glowny_panel.add(lewe_menu, minsize=150)
glowny_panel.add(panel_rozmowy, minsize=100)
glowny_panel.add(prawe_menu, minsize=150)

czy_z_pamięci_checkbox = tk.BooleanVar(value=True)
czy_szuka_online = tk.BooleanVar(value=True)
czy_szuka_z_bazy = tk.BooleanVar(value=True)
czy_podaje_szybkie_odpowiedzi = tk.BooleanVar(value=False)


czy_z_pamięci = tk.Checkbutton(
    prawe_menu,
    text="czy z pamięci ogólnej",
    variable=czy_z_pamięci_checkbox,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    selectcolor="black"
)

czy_z_pamięci.pack(side="bottom")


czy_online = tk.Checkbutton(
    prawe_menu,
    text="Wyszukiwanie Online",
    variable=czy_szuka_online,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    selectcolor="black"
)

czy_online.pack(side="bottom")


z_bazy = tk.Checkbutton(
    prawe_menu,
    text="Korzystanie z bazy",
    variable=czy_szuka_z_bazy,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    selectcolor="black"
)

z_bazy.pack(side="bottom")

Szybkie_odpowiedzi = tk.Checkbutton(
    prawe_menu,
    text="Szybkie_odpowiedzi",
    variable=czy_podaje_szybkie_odpowiedzi,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    selectcolor="black"
)

Szybkie_odpowiedzi.pack(side="bottom")


# ==== POLE ROZMOWY ====

def wyjasnij_dokladniej():
    try:
        zaznaczony_tekst = rozmowa.get(tk.SEL_FIRST, tk.SEL_LAST)
    except tk.TclError:
        print("Nie zaznaczono żadnego tekstu!")
        return

    pytanie = "Wyjaśnij dokładniej ten fragment:\n" + zaznaczony_tekst

    zapytaj_bielika(pytanie)

def pokaz_menu_rozmowy(event):
    menu_rozmowy.tk_popup(event.x_root, event.y_root)

rozmowa = tk.Text(
    panel_rozmowy,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    state="disabled",
    insertbackground="white"
)

menu_rozmowy = tk.Menu(rozmowa, tearoff=0)

menu_rozmowy.add_command(
    label="Kopiuj",
    command=lambda: rozmowa.event_generate("<<Copy>>")
)

menu_rozmowy.add_command(
    label="Zaznacz wszystko",
    command=lambda: rozmowa.tag_add("sel", "1.0", "end-1c")
)

menu_rozmowy.add_command(
    label="Wyjaśnij dokładniej",
    command= wyjasnij_dokladniej
)

rozmowa.pack(
    fill="both",
    expand=True
)

rozmowa.bind("<Button-3>", pokaz_menu_rozmowy)

# ==== DOLNY PANEL ====

dolny_panel = tk.Frame(
    okno,
    bg=konfiguracje.kolor_tla
)

dolny_panel.pack(
    fill="x"
)


# ==== POLE WIADOMOŚCI ====

pole_wiadomosci = tk.Entry(
    dolny_panel,
    bg=konfiguracje.kolor_tla,
    fg=konfiguracje.kolor_liter_zwykle,
    insertbackground="white"
)


menu_wiadomości = tk.Menu(rozmowa, tearoff=0)

menu_wiadomości.add_command(
    label="Kopiuj",
    command=lambda: pole_wiadomosci.event_generate("<<Copy>>")
)

menu_wiadomości.add_command(
    label="Wytnij",
    command=lambda: pole_wiadomosci.event_generate("<<Cut>>")
)

menu_wiadomości.add_command(
    label="Wklej",
    command=lambda: pole_wiadomosci.event_generate("<<Paste>>")
)

menu_wiadomości.add_command(
    label="Zaznacz wszystko",
    command=lambda: pole_wiadomosci.select_range(0, tk.END)
)

pole_wiadomosci.pack(
    side="left",
    fill="x",
    expand=True
)

def pokaz_menu_wiadomosci(event):
    menu_wiadomości.tk_popup(event.x_root, event.y_root)
    menu_wiadomości.grab_release()

pole_wiadomosci.bind("<Button-3>", pokaz_menu_wiadomosci)

# ==== PRZYCISK WYŚLIJ ====

przycisk = tk.Button(
    dolny_panel,
    text="Wyślij",
    command=wyslij

)

okno.bind("<Return>", lambda event: wyslij())

pole_wiadomosci.bind("<Return>", lambda event: wyslij())

przycisk.pack(
    side="right"
)


# ==== START PROGRAMU ====

def okno_logowania():

    def logowanie():

        login = pole_login.get()
        haslo = pole_haslo.get()

        polaczenie = sqlite3.connect("baza_systemowa.db")
        kursor = polaczenie.cursor()

        kursor.execute("""
            SELECT ID, Nazwa, Ranga, HasloHash
            FROM Uzytkownicy
            WHERE Nazwa = ?
        """, (login,))

        wynik = kursor.fetchone()
        polaczenie.close()

    
        if wynik is None:
            print("Nie znaleziono użytkownika!")
            return

        hash_z_bazy = wynik[3]

        if hash_z_bazy is None:
            poprawne_logowanie = True

        else:
            try:
                typ, iteracje, sol, zapisany_hash = hash_z_bazy.split("$")

                nowy_hash = hashlib.pbkdf2_hmac(
                    "sha256",
                    haslo.encode("utf-8"),
                    bytes.fromhex(sol),
                    int(iteracje)
                ).hex()

                poprawne_logowanie = (
                    typ == "pbkdf2_sha256"
                    and secrets.compare_digest(nowy_hash, zapisany_hash)
                )

            except (ValueError, TypeError):
                poprawne_logowanie = False

        if poprawne_logowanie:

            global aktualny_uzytkownik
            aktualny_uzytkownik = wynik[0]

            aktualizuj_dane_uzytkownika()

            print("Zalogowano:", login)

            okno_opcji.destroy()
            okno.deiconify()

        else:
            print("Nieprawidłowy login lub hasło!")


    okno_opcji = tk.Toplevel(okno)
    okno_opcji.title("Wybór użytkownika")
    okno_opcji.geometry("600x350")
    okno_opcji.configure(bg=konfiguracje.kolor_tla)

    # Podział okna
    podzial = tk.PanedWindow(
        okno_opcji,
        orient="horizontal",
        bg=konfiguracje.kolor_tla,
        sashwidth=3
    )
    podzial.pack(fill="both", expand=True)

    # Panele
    panel_lewy = tk.Frame(
        podzial,
        bg=konfiguracje.kolor_tla,
        width=180
    )

    panel_prawy = tk.Frame(
        podzial,
        bg=konfiguracje.kolor_tla
    )

    podzial.add(panel_lewy)
    podzial.add(panel_prawy)

    # Pola logowania
    tk.Label(
        panel_prawy,
        text="Logowanie",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle,
        font=("Arial", 16)
    ).pack(pady=15)

    tk.Label(
        panel_prawy,
        text="Login:",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle
    ).pack()

    pole_login = tk.Entry(panel_prawy)
    pole_login.pack(padx=30, fill="x")

    tk.Label(
        panel_prawy,
        text="Hasło:",
        bg=konfiguracje.kolor_tla,
        fg=konfiguracje.kolor_liter_zwykle
    ).pack(pady=(10, 0))

    pole_haslo = tk.Entry(panel_prawy, show="*")
    pole_haslo.pack(padx=30, fill="x")

    # Wybór użytkownika
    def wybierz_uzytkownika(ID, nazwa):

        pole_login.delete(0, tk.END)
        pole_login.insert(0, nazwa)

        pole_haslo.delete(0, tk.END)
        pole_haslo.focus_set()

    # Pobieranie użytkowników z bazy
    polaczenie = sqlite3.connect(
        Path(__file__).parent / "baza_systemowa.db"
    )
    kursor = polaczenie.cursor()

    kursor.execute("""
        SELECT ID, Nazwa
        FROM Uzytkownicy
        ORDER BY Nazwa
    """)

    uzytkownicy = kursor.fetchall()
    polaczenie.close()

    # Przyciski użytkowników
    for ID, nazwa in uzytkownicy:

        tk.Button(
            panel_lewy,
            text=nazwa,
            command=lambda x=ID, y=nazwa: wybierz_uzytkownika(x, y)
        ).pack(fill="x", padx=3, pady=1)

    # Przycisk logowania
    tk.Button(
        panel_prawy,
        text="Zaloguj się",
        command=logowanie ,
        
    ).pack(pady=20)


okno.minsize(600, 400)

aktualizacja_bazy_danych() 

# ==== kalendarz ====
ile_dni_wyświetlić_w_koaendarzu = range(5)
if konfiguracje.Ekran_powitalny == True:

    data = datetime.now()
    dni_tygodnia = ["Pon", "Wt", "Śr", "Czw", "Pt", "Sob", "Niedz"]

    rozmowa.config(state="normal")

    rozmowa.insert(tk.END, "Witam w ekranie startowym\nKalendarz:\n")

    for n in ile_dni_wyświetlić_w_koaendarzu :
        rozmowa.insert(tk.END, "\n" + data.strftime("%d:%m:%Y") + " " + dni_tygodnia[data.weekday()])

        with open("kalendarz.csv" , "r" , encoding="utf-8-sig") as kalendarz:
            dane = csv.DictReader(kalendarz)

            for wiersz in dane:
                if int(wiersz["month"]) == data.month and int(wiersz["day"]) == data.day:
                    okazje_oddzielone = (wiersz["Nazwa okazji / Święto"])
                    okazje_oddzielone = okazje_oddzielone.replace(",", "\n")
                    rozmowa.insert(tk.END,"\n" + okazje_oddzielone)
                    rozmowa.insert(tk.END,"\nImieniny :" +(wiersz["Imieniny"]) + "\n")


        data = data + timedelta(days=1)

    rozmowa.insert(tk.END, "\nwybierz konwersacje i możemy zaczynać : )\n")

    rozmowa.config(state="disabled")

okno_logowania()

okno.mainloop()