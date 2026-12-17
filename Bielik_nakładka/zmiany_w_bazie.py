
import sqlite3
import hashlib
import secrets
from pathlib import Path

SCIEZKA_BAZY = Path(__file__).parent / "baza_systemowa.db"

haslo = "1234"

# Generowanie losowej soli
sol = secrets.token_bytes(16)

# Tworzenie hasha
hash_hasla = hashlib.pbkdf2_hmac(
    "sha256",
    haslo.encode("utf-8"),
    sol,
    600_000
)

# Zapis soli i hasha w jednym ciągu
zapis = f"pbkdf2_sha256$600000${sol.hex()}${hash_hasla.hex()}"

polaczenie = sqlite3.connect(SCIEZKA_BAZY)
kursor = polaczenie.cursor()

try:
    kursor.execute("""
        UPDATE Uzytkownicy
        SET HasloHash = ?
        WHERE Nazwa = 'admin'
    """, (zapis,))

    if kursor.rowcount == 0:
        print("Nie znaleziono administratora!")
    else:
        polaczenie.commit()
        print("Hasło administratora zostało zmienione.")

except Exception as e:
    polaczenie.rollback()
    print("Błąd:", e)

finally:
    polaczenie.close()
