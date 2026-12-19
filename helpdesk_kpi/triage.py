"""Kategoryzacja zgłoszeń helpdesku.

Najpierw reguły słów kluczowych (szybkie, przewidywalne, bez kosztów).
Zgłoszenia, których reguły nie rozpoznają, mogą trafić do modelu językowego
(opcjonalnie, tylko gdy ustawiono ANTHROPIC_API_KEY) — inaczej dostają "Inne".
"""

from __future__ import annotations

import json
import os
import re
import urllib.request

CATEGORIES: dict[str, list[str]] = {
    "Konto i hasło": [r"has[łl]o", r"zablokowan", r"logowan", r"\bmfa\b", r"authenticator", r"konto"],
    "Microsoft 365": [r"outlook", r"teams", r"onedrive", r"sharepoint", r"excel", r"skrzynk", r"licencj"],
    "Sieć i VPN": [r"\bvpn\b", r"wi-?fi", r"sie[cć]", r"internet", r"brak po[łl][aą]czenia", r"\bdns\b"],
    "Drukarki": [r"drukark", r"drukowan", r"skaner", r"toner"],
    "Sprzęt": [r"laptop", r"monitor", r"klawiatur", r"mysz", r"stacj[aęi] dokuj", r"bateri", r"ekran"],
    "Urządzenia mobilne": [r"telefon", r"smartfon", r"android", r"iphone", r"\bios\b", r"intune"],
    "Nowy pracownik": [r"nowy pracownik", r"nowa osoba", r"onboarding", r"za[łl]o[żz]enie konta", r"wydanie sprz[eę]tu"],
}

FALLBACK = "Inne"


def classify_rules(text: str) -> str | None:
    """Zwraca kategorię z reguł albo None, gdy żadna reguła nie pasuje."""
    lowered = text.lower()
    best, best_hits = None, 0
    for category, patterns in CATEGORIES.items():
        hits = sum(1 for p in patterns if re.search(p, lowered))
        if hits > best_hits:
            best, best_hits = category, hits
    return best


def classify_llm(text: str, api_key: str, model: str = "claude-haiku-5-5") -> str:
    """Kategoria od modelu Claude; odpowiedź spoza listy -> FALLBACK."""
    allowed = list(CATEGORIES) + [FALLBACK]
    prompt = (
        "Przypisz zgłoszenie helpdesku do jednej kategorii z listy. "
        f"Lista: {', '.join(allowed)}. Odpowiedz samą nazwą kategorii.\n\n"
        f"Zgłoszenie: {text}"
    )
    body = json.dumps({
        "model": model,
        "max_tokens": 20,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        answer = json.loads(resp.read())["content"][0]["text"].strip()
    return answer if answer in allowed else FALLBACK


def classify(text: str, use_llm: bool | None = None) -> tuple[str, str]:
    """Zwraca (kategoria, źródło): źródło to 'reguły', 'LLM' albo 'brak'."""
    category = classify_rules(text)
    if category:
        return category, "reguły"
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if use_llm is None:
        use_llm = bool(api_key)
    if use_llm and api_key:
        try:
            return classify_llm(text, api_key), "LLM"
        except Exception:  # sieć/limit API: raport ma powstać mimo to
            return FALLBACK, "brak"
    return FALLBACK, "brak"
