"""Uruchomienie: python -m helpdesk_kpi data/zgloszenia_demo.csv --tydzien 2026-12-07 --out raport.html"""

from __future__ import annotations

import argparse
from pathlib import Path

from .kpi import build, enrich, load
from .report import render


def main() -> None:
    p = argparse.ArgumentParser(description="Tygodniowy raport KPI helpdesku z eksportu zgłoszeń")
    p.add_argument("plik", help="eksport zgłoszeń: CSV albo XLSX")
    p.add_argument("--tydzien", required=True, help="poniedziałek raportowanego tygodnia, RRRR-MM-DD")
    p.add_argument("--out", default="raport.html")
    p.add_argument("--bez-llm", action="store_true", help="tylko reguły, bez zapytań do modelu")
    a = p.parse_args()

    df = enrich(load(a.plik), use_llm=False if a.bez_llm else None)
    report = build(df, a.tydzien)
    Path(a.out).write_text(render(report), encoding="utf-8")
    print(f"Raport: {a.out} · zgłoszeń: {report.total} · w SLA: {report.sla_pct}% · MTTR: {report.mttr_h} h")


if __name__ == "__main__":
    main()
