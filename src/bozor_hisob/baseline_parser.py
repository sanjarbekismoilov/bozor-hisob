"""Simple keyword and regex baseline parser for controlled comparison (H1).

Intentionally implements standard direct pattern matching on Latin text without:
- Cyrillic-to-Latin transliteration
- Spoken Uzbek numeral conversion
- Colloquial verb or suffix normalization
- Fuzzy product spelling recovery or split-number repair
"""

from __future__ import annotations

import re
from typing import List, Optional

from .uzbek_parser import ParseResult, load_catalog


def parse_baseline_utterance(text: str, catalog: Optional[List[dict]] = None) -> ParseResult:
    if catalog is None:
        catalog = load_catalog()

    lower = text.strip().lower()

    # Exact action keyword check
    if "chiridi" in lower:
        action = "spoilage"
    elif "olib keldim" in lower:
        action = "restock"
    elif "sotdim" in lower:
        action = "sale"
    else:
        action = "invalid"

    if action == "invalid":
        return ParseResult(
            raw_text=text,
            normalized_text=lower,
            action="invalid",
            product=None,
            qty_kg=None,
            amount_uzs=0,
            confidence="low",
            missing_fields=[],
        )

    # Exact canonical product name check (word boundary)
    product: Optional[str] = None
    for prod in catalog:
        pid = prod["id"]
        if re.search(rf"\b{re.escape(pid)}\b", lower):
            product = pid
            break

    # Simple digit + unit regex for weight
    qty_kg: Optional[float] = None
    m_kg = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:kg|kilo)\b", lower)
    m_g = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:gramm|gr|g)\b", lower)
    if m_kg:
        qty_kg = round(float(m_kg.group(1)), 4)
    elif m_g:
        qty_kg = round(float(m_g.group(1)) / 1000.0, 4)

    # Simple digit + currency regex for amount
    amount_uzs = 0
    if action in ("sale", "restock"):
        m_ming = re.search(r"\b(\d+)\s*ming(?:ga)?\b", lower)
        m_som = re.search(r"\b(\d{4,})\s*so'm(?:ga)?\b", lower)
        if m_ming:
            amount_uzs = int(m_ming.group(1)) * 1000
        elif m_som:
            amount_uzs = int(m_som.group(1))

    missing: List[str] = []
    if product is None:
        missing.append("product")
    if qty_kg is None or qty_kg <= 0:
        missing.append("qty_kg")
    if action in ("sale", "restock") and amount_uzs <= 0:
        missing.append("amount_uzs")

    if missing:
        return ParseResult(
            raw_text=text,
            normalized_text=lower,
            action="invalid" if len(missing) >= 2 else action,
            product=product,
            qty_kg=qty_kg,
            amount_uzs=amount_uzs,
            confidence="low",
            missing_fields=missing,
        )

    return ParseResult(
        raw_text=text,
        normalized_text=lower,
        action=action,
        product=product,
        qty_kg=qty_kg,
        amount_uzs=amount_uzs,
        confidence="high",
        missing_fields=[],
    )
