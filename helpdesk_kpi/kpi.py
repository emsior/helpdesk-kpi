"""Wskaźniki helpdesku z eksportu zgłoszeń (CSV/XLSX)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .triage import classify

# Docelowy czas rozwiązania wg priorytetu, w godzinach (do zmiany pod umowę SLA firmy).
SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}

REQUIRED = ["id", "utworzono", "zamknieto", "priorytet", "temat", "opis", "uzytkownik"]


@dataclass
class Report:
    period: str
    total: int
    closed: int
    open_: int
    mttr_h: float
    sla_pct: float
    by_category: pd.DataFrame
    by_day: pd.DataFrame
    breaches: pd.DataFrame
    repeat: pd.DataFrame
    wow: dict = field(default_factory=dict)


def load(path: str) -> pd.DataFrame:
    df = pd.read_excel(path) if path.lower().endswith((".xlsx", ".xls")) else pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Brak kolumn w eksporcie: {', '.join(missing)}")
    df["utworzono"] = pd.to_datetime(df["utworzono"])
    df["zamknieto"] = pd.to_datetime(df["zamknieto"], errors="coerce")
    df["priorytet"] = df["priorytet"].astype(str).str.upper().str.strip()
    return df


def enrich(df: pd.DataFrame, use_llm: bool | None = None) -> pd.DataFrame:
    df = df.copy()
    pairs = [classify(f"{t} {o}", use_llm) for t, o in zip(df["temat"], df["opis"])]
    df["kategoria"] = [p[0] for p in pairs]
    df["zrodlo_kategorii"] = [p[1] for p in pairs]
    df["czas_h"] = (df["zamknieto"] - df["utworzono"]).dt.total_seconds() / 3600
    df["sla_h"] = df["priorytet"].map(SLA_HOURS).fillna(SLA_HOURS["P3"])
    df["w_sla"] = df["czas_h"] <= df["sla_h"]
    return df


def _week_stats(df: pd.DataFrame) -> dict:
    closed = df[df["zamknieto"].notna()]
    return {
        "zgłoszenia": len(df),
        "MTTR [h]": round(closed["czas_h"].median(), 1) if len(closed) else 0.0,
        "w SLA [%]": round(100 * closed["w_sla"].mean(), 1) if len(closed) else 0.0,
    }


DNI = ["pon", "wt", "śr", "czw", "pt", "sob", "nd"]


def build(df: pd.DataFrame, week_start: str, min_repeat: int = 3) -> Report:
    start = pd.Timestamp(week_start)
    end = start + pd.Timedelta(days=7)
    week = df[(df["utworzono"] >= start) & (df["utworzono"] < end)].copy()
    prev = df[(df["utworzono"] >= start - pd.Timedelta(days=7)) & (df["utworzono"] < start)].copy()
    # Each cohort is a snapshot at its own exclusive week-end boundary.
    for cohort, cutoff in ((week, end), (prev, start)):
        late = cohort["zamknieto"] >= cutoff
        cohort.loc[late, "zamknieto"] = pd.NaT
        cohort.loc[late, "czas_h"] = float("nan")
        cohort.loc[late, "w_sla"] = False
    closed = week[week["zamknieto"].notna()]

    by_category = (
        week.groupby("kategoria")
        .agg(zgłoszenia=("id", "count"), MTTR_h=("czas_h", "median"))
        .round(1)
        .sort_values("zgłoszenia", ascending=False)
        .reset_index()
    )
    by_day = (
        week.sort_values("utworzono")
        .assign(dzien=lambda d: d["utworzono"].dt.dayofweek.map(lambda i: DNI[i]) + d["utworzono"].dt.strftime(" %d.%m"))
        .groupby("dzien", sort=False)["id"].count()
        .rename("zgłoszenia").reset_index()
    )
    breaches = closed[~closed["w_sla"]].assign(przekroczenie_h=lambda d: (d["czas_h"] - d["sla_h"]).round(1))
    breaches = (
        breaches.sort_values("przekroczenie_h", ascending=False)
        .head(10)[["id", "priorytet", "kategoria", "temat", "sla_h", "przekroczenie_h"]]
        .rename(columns={"sla_h": "SLA [h]", "przekroczenie_h": "ponad SLA [h]"})
    )
    repeat = (
        week.groupby(["uzytkownik", "kategoria"])["id"].count()
        .rename("zgłoszenia").reset_index()
        .query("`zgłoszenia` >= @min_repeat")
        .sort_values("zgłoszenia", ascending=False)
        .head(10)
    )
    this, before = _week_stats(week), _week_stats(prev)
    wow = {k: (this[k], before[k], round(this[k] - before[k], 1)) for k in this}

    return Report(
        period=f"{start:%d.%m.%Y} – {(end - pd.Timedelta(days=1)):%d.%m.%Y}",
        total=len(week),
        closed=len(closed),
        open_=len(week) - len(closed),
        mttr_h=this["MTTR [h]"],
        sla_pct=this["w SLA [%]"],
        by_category=by_category,
        by_day=by_day,
        breaches=breaches,
        repeat=repeat,
        wow=wow,
    )
