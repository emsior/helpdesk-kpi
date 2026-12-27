import pandas as pd
import pytest
from helpdesk_kpi.kpi import build, enrich


def test_week_cutoff_is_exclusive_and_snapshot_consistent():
    df = pd.DataFrame({
        "id": ["in", "boundary", "late", "open", "prev-in", "prev-late"],
        "utworzono": pd.to_datetime(["2026-12-13 12:00", "2026-12-13 12:00", "2026-12-13 12:00", "2026-12-13 12:00", "2026-12-06 12:00", "2026-12-06 12:00"]),
        "zamknieto": pd.to_datetime(["2026-12-13 14:00", "2026-12-14 00:00", "2026-12-15 12:00", None, "2026-12-06 14:00", "2026-12-07 12:00"]),
        "priorytet": ["P1"] * 6,
        "temat": ["VPN"] * 6,
        "opis": ["VPN"] * 6,
        "uzytkownik": ["synthetic"] * 6,
    })
    r = build(enrich(df, use_llm=False), "2026-12-07")
    assert (r.total, r.closed, r.open_) == (4, 1, 3)
    assert (r.mttr_h, r.sla_pct) == (2.0, 100.0)
    assert r.breaches.empty
    assert r.by_category.iloc[0]["MTTR_h"] == 2.0
    assert r.wow["MTTR [h]"] == (2.0, 2.0, 0.0)
    assert r.wow["w SLA [%]"] == (100.0, 100.0, 0.0)


def test_demo_historical_open_at_end():
    from helpdesk_kpi.kpi import load
    r = build(enrich(load("data/zgloszenia_demo.csv"), use_llm=False), "2026-12-07")
    assert (r.total, r.closed, r.open_) == (119, 105, 14)