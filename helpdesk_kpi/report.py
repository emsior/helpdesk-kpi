"""Raport HTML w jednym pliku (bez zależności zewnętrznych, da się wysłać mailem)."""

from __future__ import annotations

import html

from .kpi import Report

# Co zrobić, gdy dana kategoria dominuje — propozycja dla zespołu, nie automatyczna zmiana.
HINTS = {
    "Konto i hasło": "Propozycja: samoobsługowy reset hasła (SSPR w Entra ID) i instrukcja zmiany telefonu do MFA w bazie wiedzy.",
    "Microsoft 365": "Propozycja: artykuł w bazie wiedzy dla najczęstszego problemu i sprawdzenie, czy nie ma wspólnej przyczyny (licencje, aktualizacja).",
    "Sieć i VPN": "Propozycja: sprawdzić, czy zgłoszenia skupiają się w jednej lokalizacji albo godzinie — to wskazuje na infrastrukturę, nie użytkownika.",
    "Nowy pracownik": "Propozycja: szablon onboardingu (konto, licencje, sprzęt) uruchamiany jednym zgłoszeniem z HR.",
    "Sprzęt": "Propozycja: zestawić zgłoszenia z wiekiem sprzętu w ewidencji, żeby zaplanować wymiany.",
}


def _table(df) -> str:
    if df.empty:
        return "<p class='muted'>Brak.</p>"
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    rows = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>"
        for row in df.itertuples(index=False)
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"


def _bars(df, label: str, value: str) -> str:
    if df.empty:
        return ""
    top = max(df[value].max(), 1)
    out = []
    for row in df.itertuples(index=False):
        name, val = getattr(row, label), getattr(row, value)
        width = 100 * val / top
        out.append(
            f"<div class='bar'><span class='lbl'>{html.escape(str(name))}</span>"
            f"<span class='track'><span class='fill' style='width:{width:.0f}%'></span></span>"
            f"<span class='val'>{val}</span></div>"
        )
    return "".join(out)


def _delta(v: float, lower_is_better: bool) -> str:
    if v == 0:
        return "<span class='muted'>bez zmian</span>"
    good = (v < 0) if lower_is_better else (v > 0)
    sign = "+" if v > 0 else ""
    return f"<span class='{'good' if good else 'bad'}'>{sign}{v} vs poprzedni tydzień</span>"


def render(r: Report) -> str:
    w = r.wow
    tiles = [
        ("Zgłoszenia", r.total, _delta(w["zgłoszenia"][2], True)),
        ("Mediana czasu rozwiązania", f"{r.mttr_h} h", _delta(w["MTTR [h]"][2], True)),
        ("Zamknięte w SLA", f"{r.sla_pct}%", _delta(w["w SLA [%]"][2], False)),
        ("Otwarte na koniec tygodnia", r.open_, ""),
    ]
    tiles_html = "".join(
        f"<div class='tile'><div class='k'>{k}</div><div class='v'>{v}</div><div class='d'>{d}</div></div>"
        for k, v, d in tiles
    )
    top_cat = r.by_category.iloc[0]["kategoria"] if not r.by_category.empty else "-"
    top_share = round(100 * r.by_category.iloc[0]["zgłoszenia"] / max(r.total, 1)) if not r.by_category.empty else 0
    hint = HINTS.get(top_cat, "")
    return f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8"><title>Helpdesk — raport tygodniowy {r.period}</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;max-width:980px;margin:32px auto;padding:0 20px;color:#1d1d1f}}
h1{{font-size:24px;margin-bottom:4px}} h2{{font-size:17px;margin-top:32px;border-bottom:1px solid #e3e3e3;padding-bottom:6px}}
.muted{{color:#6e6e73}} .good{{color:#1a7f37}} .bad{{color:#c62828}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:20px}}
.tile{{border:1px solid #e3e3e3;border-radius:8px;padding:14px}} .k{{font-size:13px;color:#6e6e73}}
.v{{font-size:28px;font-weight:600;margin:6px 0}} .d{{font-size:12px}}
.bar{{display:flex;align-items:center;gap:10px;margin:6px 0;font-size:14px}}
.lbl{{width:190px}} .track{{flex:1;background:#f0f0f2;border-radius:4px;height:14px}}
.fill{{display:block;height:14px;background:#d32f2f;border-radius:4px}} .val{{width:36px;text-align:right}}
table{{border-collapse:collapse;width:100%;font-size:14px}} th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid #eee}}
th{{background:#fafafa}}
</style></head><body>
<h1>Helpdesk — raport tygodniowy</h1>
<div class="muted">Okres: {r.period} · zgłoszeń zamkniętych: {r.closed} z {r.total}</div>
<div class="tiles">{tiles_html}</div>
<h2>Zgłoszenia według kategorii</h2>
<p>Najwięcej pracy w tym tygodniu: <b>{html.escape(str(top_cat))}</b> ({top_share}% zgłoszeń). {hint}</p>
{_bars(r.by_category, "kategoria", "zgłoszenia")}
<h2>Zgłoszenia według dnia</h2>
{_bars(r.by_day, "dzien", "zgłoszenia")}
<h2>Przekroczone SLA</h2>
{_table(r.breaches)}
<h2>Powtarzające się problemy (ten sam użytkownik, ta sama kategoria)</h2>
<p class="muted">Kandydaci do artykułu w bazie wiedzy albo do automatyzacji.</p>
{_table(r.repeat)}
</body></html>"""
