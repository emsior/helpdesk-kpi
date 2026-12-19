import pandas as pd
import pytest

from helpdesk_kpi.kpi import build, enrich, load
from helpdesk_kpi.report import render
from helpdesk_kpi.triage import FALLBACK, classify, classify_rules


@pytest.mark.parametrize("text,expected", [
    ("Zapomniane hasło, konto zablokowane", "Konto i hasło"),
    ("Outlook nie pobiera poczty", "Microsoft 365"),
    ("VPN rozłącza się", "Sieć i VPN"),
    ("Drukarka nie drukuje", "Drukarki"),
    ("Monitor czarny po stacji dokującej", "Sprzęt"),
    ("Telefon Android bez poczty po zmianie hasła", "Urządzenia mobilne"),
    ("Proszę o założenie konta dla nowy pracownik", "Nowy pracownik"),
])
def test_rules(text, expected):
    assert classify_rules(text) == expected


def test_unknown_without_llm_goes_to_fallback(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert classify("Proszę o uprawnienia do folderu") == (FALLBACK, "brak")


def test_llm_error_does_not_break_report(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")

    def boom(*a, **k):
        raise OSError("brak sieci")

    monkeypatch.setattr("helpdesk_kpi.triage.classify_llm", boom)
    assert classify("Coś zupełnie innego") == (FALLBACK, "brak")


def _frame():
    return pd.DataFrame({
        "id": ["A", "B", "C", "D", "E"],
        "utworzono": pd.to_datetime(["2026-12-07 08:00", "2026-12-07 09:00", "2026-12-08 10:00",
                                     "2026-12-09 11:00", "2026-11-30 08:00"]),
        "zamknieto": pd.to_datetime(["2026-12-07 10:00", "2026-12-08 09:00", None,
                                     "2026-12-09 12:00", "2026-11-30 09:00"]),
        "priorytet": ["P1", "P2", "P3", "P3", "P3"],
        "temat": ["Hasło", "Outlook", "VPN", "Hasło", "Drukarka"],
        "opis": ["konto zablokowane", "skrzynka", "rozłącza", "konto zablokowane", "toner"],
        "uzytkownik": ["u1", "u2", "u3", "u1", "u4"],
    })


def test_kpi_week():
    r = build(enrich(_frame(), use_llm=False), "2026-12-07", min_repeat=2)
    assert r.total == 4 and r.closed == 3 and r.open_ == 1
    # A: 2 h (P1, SLA 4 h) ok; B: 24 h (P2, SLA 8 h) przekroczone; D: 1 h ok
    assert r.sla_pct == pytest.approx(66.7)
    assert list(r.breaches["id"]) == ["B"]
    assert r.mttr_h == 2.0
    assert r.repeat.iloc[0]["uzytkownik"] == "u1"
    assert r.wow["zgłoszenia"] == (4, 1, 3)


def test_missing_columns(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("id,temat\n1,a\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Brak kolumn"):
        load(str(p))


def test_render_contains_sections():
    html = render(build(enrich(_frame(), use_llm=False), "2026-12-07", min_repeat=2))
    for part in ["raport tygodniowy", "Przekroczone SLA", "Powtarzające się problemy", "Konto i hasło"]:
        assert part in html
