"""Generuje SYNTETYCZNY eksport zgłoszeń do demo (żadnych prawdziwych danych)."""
import random
from datetime import datetime, timedelta
import csv

random.seed(42)  # powtarzalne demo
TEMATY = [
    ("Zapomniane hasło do konta", "Użytkownik nie może się zalogować, konto zablokowane po 5 próbach"),
    ("Outlook nie synchronizuje poczty", "Skrzynka w Outlook nie pobiera nowych wiadomości od rana"),
    ("Brak połączenia z VPN", "Praca zdalna, VPN rozłącza się co kilka minut"),
    ("Drukarka na hali nie drukuje", "Drukarka zgłasza błąd papieru, wydruki stoją w kolejce"),
    ("Monitor nie wykrywa sygnału", "Po podłączeniu do stacji dokującej monitor jest czarny"),
    ("Teams - brak dźwięku", "Na spotkaniach w Teams nikt mnie nie słyszy"),
    ("Nowy pracownik od poniedziałku", "Proszę o założenie konta i wydanie sprzętu dla nowego pracownika"),
    ("Telefon służbowy - poczta", "Na telefonie Android nie działa poczta firmowa po zmianie hasła"),
    ("Wolny laptop", "Laptop bardzo wolno startuje, wentylator głośny"),
    ("Dostęp do folderu na dysku", "Proszę o uprawnienia do folderu działu jakości"),
    ("MFA nowy telefon", "Zmiana telefonu, Authenticator nie generuje kodów"),
    ("Wi-Fi w sali konferencyjnej", "Brak internetu przez Wi-Fi w sali B"),
]
PRIORYTETY = ["P1"] * 1 + ["P2"] * 3 + ["P3"] * 6
UZYTKOWNICY = [f"user{n:02d}" for n in range(1, 31)]
start = datetime(2026, 11, 30, 6, 0)
rows = []
for i in range(1, 241):
    otw = start + timedelta(days=random.randint(0, 13), hours=random.randint(0, 15), minutes=random.randint(0, 59))
    temat, opis = random.choice(TEMATY)
    prio = random.choice(PRIORYTETY)
    hours = random.lognormvariate(1.6 if prio != "P1" else 0.9, 0.9)
    zam = otw + timedelta(hours=hours)
    if otw > datetime(2026, 12, 13, 12) and random.random() < 0.5:
        zam = None
    rows.append({
        "id": f"INC{100000 + i}", "utworzono": otw.isoformat(sep=" ", timespec="minutes"),
        "zamknieto": zam.isoformat(sep=" ", timespec="minutes") if zam else "",
        "priorytet": prio, "temat": temat, "opis": opis, "uzytkownik": random.choice(UZYTKOWNICY),
    })
rows.sort(key=lambda r: r["utworzono"])
with open("data/zgloszenia_demo.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), "zgłoszeń")
