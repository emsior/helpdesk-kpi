# helpdesk-kpi — tygodniowy raport helpdesku z eksportu zgłoszeń

Eksport zgłoszeń z narzędzia ITSM (ServiceNow, Jira, Freshdesk — CSV albo XLSX) → jeden plik HTML z raportem tygodniowym:

- **kategoryzacja zgłoszeń**: reguły słów kluczowych; zgłoszenia, których reguły nie rozpoznają, opcjonalnie klasyfikuje model Claude (tylko gdy ustawiono `ANTHROPIC_API_KEY`, przy błędzie sieci raport i tak powstaje);
- **KPI**: liczba zgłoszeń, mediana czasu rozwiązania, % zamkniętych w SLA (P1 4 h, P2 8 h, P3 24 h, P4 72 h — do zmiany w `kpi.py`), porównanie z poprzednim tygodniem;
- **stan na koniec tygodnia**: każdy tydzień (także poprzedni w porównaniu) liczony jest tak, jak wyglądał na koniec niedzieli; zgłoszenie zamknięte później liczy się jako otwarte, więc nie wchodzi do mediany, % SLA ani listy przekroczeń;
- **przekroczone SLA**: 10 największych przekroczeń;
- **powtarzające się problemy**: ten sam użytkownik i ta sama kategoria ≥ 3 razy w tygodniu → kandydaci do bazy wiedzy albo automatyzacji;
- **propozycja działania** dla kategorii, która dominuje (np. samoobsługowy reset hasła w Entra ID).

![Raport demo](docs/raport_demo.png)

## Uruchomienie

```powershell
pip install pandas openpyxl
python -m helpdesk_kpi data/zgloszenia_demo.csv --tydzien 2026-12-07 --out raport.html --bez-llm
```

Wymagane kolumny eksportu: `id, utworzono, zamknieto, priorytet, temat, opis, uzytkownik`.

## Testy

```powershell
pip install pytest
python -m pytest -q
```

## Dane

`data/zgloszenia_demo.csv` to **dane syntetyczne** z `generuj_demo.py` (ziarno 42) — żadnych prawdziwych użytkowników ani zgłoszeń.

Autor: Michał Prochera · prochpc@gmail.com · licencja MIT
