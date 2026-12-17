
import sqlite3
import tkinter as tk
from tkinter import ttk
from pathlib import Path


# Ścieżka do bazy danych używanej przez aktualizacja_bazy_danych()
SCIEZKA_BAZY = Path(__file__).parent / "baza_systemowa.db"


def polacz_z_baza():
    return sqlite3.connect(SCIEZKA_BAZY)


class PrzegladarkaBazy:

    def __init__(self, root):
        self.root = root
        root.title("Podgląd bazy danych")
        root.geometry("1100x600")

        # Górny pasek
        pasek = ttk.Frame(root, padding=8)
        pasek.pack(fill="x")

        ttk.Label(pasek, text="Tabela:").pack(side="left")

        self.wybor_tabeli = tk.StringVar()

        self.lista_tabel = ttk.Combobox(
            pasek,
            textvariable=self.wybor_tabeli,
            state="readonly",
            width=30
        )

        self.lista_tabel.pack(side="left", padx=8)
        self.lista_tabel.bind(
            "<<ComboboxSelected>>",
            self.wczytaj_tabele
        )

        ttk.Button(
            pasek,
            text="Odśwież",
            command=self.odswiez_tabele
        ).pack(side="left")

        # Informacje o bazie
        self.info = ttk.Label(
            root,
            text=f"Baza: {SCIEZKA_BAZY}"
        )
        self.info.pack(fill="x", padx=8)

        # Obszar tabeli
        obszar = ttk.Frame(root, padding=8)
        obszar.pack(fill="both", expand=True)

        self.tabela = ttk.Treeview(
            obszar,
            show="headings"
        )

        pionowy = ttk.Scrollbar(
            obszar,
            orient="vertical",
            command=self.tabela.yview
        )

        poziomy = ttk.Scrollbar(
            obszar,
            orient="horizontal",
            command=self.tabela.xview
        )

        self.tabela.configure(
            yscrollcommand=pionowy.set,
            xscrollcommand=poziomy.set
        )

        self.tabela.grid(row=0, column=0, sticky="nsew")
        pionowy.grid(row=0, column=1, sticky="ns")
        poziomy.grid(row=1, column=0, sticky="ew")

        obszar.rowconfigure(0, weight=1)
        obszar.columnconfigure(0, weight=1)

        self.odswiez_tabele()

    def odswiez_tabele(self):

        with polacz_z_baza() as baza:

            wynik = baza.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """).fetchall()

        nazwy = [wiersz[0] for wiersz in wynik]

        self.lista_tabel["values"] = nazwy

        if nazwy:
            if self.wybor_tabeli.get() not in nazwy:
                self.wybor_tabeli.set(nazwy[0])

            self.wczytaj_tabele()

        else:
            self.wyczysc_widok()

    def wyczysc_widok(self):

        self.tabela.delete(*self.tabela.get_children())
        self.tabela["columns"] = ()

    def wczytaj_tabele(self, event=None):

        nazwa = self.wybor_tabeli.get()

        if not nazwa:
            return

        with polacz_z_baza() as baza:

            kursor = baza.execute(f'SELECT * FROM "{nazwa}"')

            kolumny = [
                opis[0] for opis in kursor.description
            ]

            rekordy = kursor.fetchall()

        self.tabela.delete(*self.tabela.get_children())
        self.tabela["columns"] = kolumny

        for kolumna in kolumny:
            self.tabela.heading(kolumna, text=kolumna)
            self.tabela.column(
                kolumna,
                width=150,
                minwidth=80,
                stretch=True
            )

        for rekord in rekordy:
            self.tabela.insert(
                "",
                "end",
                values=rekord
            )

        self.info.config(
            text=f"Baza: {SCIEZKA_BAZY} | "
                 f"Tabela: {nazwa} | "
                 f"Rekordów: {len(rekordy)}"
        )


if __name__ == "__main__":

    okno = tk.Tk()
    PrzegladarkaBazy(okno)
    okno.mainloop()