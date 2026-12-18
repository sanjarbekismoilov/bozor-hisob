"""Deterministic rule-based Uzbek market utterance parser.

Handles Cyrillic-to-Latin Uzbek transliteration, spoken Uzbek numerals,
split decimals and space-separated thousands, weight/currency unit conversion,
Uzbek morphological suffixes, fuzzy product matching, and non-transaction rejection.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "products_catalog.json"

CYRILLIC_TO_LATIN: Dict[str, str] = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "s", "ч": "ch", "ш": "sh", "ъ": "'", "ь": "",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h",
}

UNITS_MAP: Dict[str, int] = {
    "bir": 1, "bitta": 1,
    "ikki": 2, "ikkita": 2,
    "uch": 3, "uchta": 3,
    "to'rt": 4, "tort": 4, "to'rtta": 4, "tortta": 4,
    "besh": 5, "beshta": 5,
    "olti": 6, "oltita": 6,
    "yetti": 7, "yettita": 7,
    "sakkiz": 8, "sakkizta": 8,
    "to'qqiz": 9, "toqqiz": 9, "toqiz": 9,
}

TENS_MAP: Dict[str, int] = {
    "o'n": 10, "on": 10,
    "yigirma": 20,
    "o'ttiz": 30, "ottiz": 30,
    "qirq": 40,
    "ellik": 50,
    "oltmish": 60,
    "yetmish": 70,
    "sakson": 80,
    "to'qson": 90, "toqson": 90,
}

FRACTION_MAP: Dict[str, float] = {
    "yarim": 0.5,
    "chorak": 0.25,
}

QUESTION_OR_CHATTER_CUES = (
    "qancha", "necha", "turadi", "salom", "yaxshimisiz", "rahmat", "allo",
    "eshitilyaptimi", "beringchi", "yopiladi", "yozaman",
)

SPOILAGE_CUES = (
    "chiridi", "cheridi", "chirdi", "chirib", "aynidi", "aynedi", "aynib",
    "buzildi", "buzldi", "buzilib", "tashladim", "yaroqsiz", "isrof",
)

RESTOCK_CUES = (
    "olib keldim", "ob keldim", "keldi", "kirim", "xarid", "sotib oldim",
)

SALE_CUES = (
    "sotdim", "berdim", "ketdi", "sotildi",
)

STOP_TOKENS = {
    "kilo", "kg", "kilogramm", "gramm", "gram", "gr", "g", "ming", "mingga",
    "mingdan", "so'm", "som", "so'mga", "somga", "sum", "sotdim", "berdim",
    "ketdi", "chiridi", "cheridi", "chirdi", "aynidi", "aynedi", "buzildi",
    "buzldi", "tashladim", "yaroqsiz", "bo'ldi", "boldi", "olib", "ob",
    "keldim", "keldi", "kirim", "qildim", "aka", "mana", "hozir", "xo'p",
    "xop", "emas", "bir", "ikki", "uch", "to'rt", "tort", "besh", "olti",
    "yetti", "sakkiz", "to'qqiz", "yarim", "chorak", "yuz",
}


@dataclass
class ParseResult:
    raw_text: str
    normalized_text: str
    action: str  # sale | spoilage | restock | invalid
    product: Optional[str] = None
    qty_kg: Optional[float] = None
    amount_uzs: int = 0
    confidence: str = "low"  # high | medium | low
    missing_fields: List[str] = field(default_factory=list)


def load_catalog(path: Path = DEFAULT_CATALOG_PATH) -> List[dict]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data["products"]


def transliterate_cyrillic(text: str) -> str:
    out: List[str] = []
    for ch in text.lower():
        out.append(CYRILLIC_TO_LATIN.get(ch, ch))
    return "".join(out)


def normalize_text(text: str) -> str:
    """Clean raw Uzbek voice text before slot extraction.

    Steps:
    1. Transliterate Cyrillic Uzbek letters to standard Latin script.
    2. Normalize apostrophes and decimal commas (e.g. '2,5' -> '2.5').
    3. If the speaker self-corrected using 'emas', keep only the corrected phrase after 'emas'.
    4. Rejoin space-separated thousands ('19 000' -> '19000') and split decimals ('1 5 kilo' -> '1.5 kilo').
    """
    norm = transliterate_cyrillic(text)
    norm = norm.replace("‘", "'").replace("’", "'").replace("`", "'").replace("ʼ", "'")
    # Convert decimal comma between digits (e.g. 2,5 -> 2.5)
    norm = re.sub(r"(\d),(\d)", r"\1.\2", norm)
    # Remove punctuation except apostrophe, dot, and question mark
    norm = re.sub(r"[^\w\s'.?]", " ", norm)
    norm = re.sub(r"\s+", " ", norm).strip()

    # Handle Uzbek self-correction marker "emas" (discard preceding corrected segment)
    if " emas " in f" {norm} ":
        norm = norm.split("emas")[-1].strip()

    # Merge space-separated thousands (e.g., "19 000" -> "19000")
    norm = re.sub(r"\b(\d{1,3})\s+(000)\b", r"\1\2", norm)

    # Merge split single-decimal weight before unit (e.g., "1 5 kilo" -> "1.5 kilo")
    norm = re.sub(
        r"\b(\d+)\s+(\d)\s+(kilo|kg|kilogramm)\b",
        r"\1.\2 \3",
        norm,
    )
    return norm


def convert_spoken_numerals(text: str) -> str:
    """Convert contiguous spoken Uzbek numeral phrases into numeric tokens.

    Preserves 'ming' / 'mingga' so downstream currency parsing recognizes thousands.
    """
    tokens = text.split()
    result: List[str] = []
    i = 0
    n = len(tokens)

    while i < n:
        tok = tokens[i]
        is_num_word = tok in UNITS_MAP or tok in TENS_MAP or tok in FRACTION_MAP or tok == "yuz"
        if not is_num_word:
            result.append(tok)
            i += 1
            continue

        # Parse a contiguous sequence of spoken number words
        total: float = 0.0
        current: float = 0.0
        consumed = 0

        while i + consumed < n:
            w = tokens[i + consumed]
            if w in UNITS_MAP:
                current += UNITS_MAP[w]
                consumed += 1
            elif w in TENS_MAP:
                current += TENS_MAP[w]
                consumed += 1
            elif w == "yuz":
                current = (current if current > 0 else 1.0) * 100.0
                consumed += 1
            elif w in FRACTION_MAP:
                current += FRACTION_MAP[w]
                consumed += 1
            else:
                break

        total += current
        if total == int(total):
            result.append(str(int(total)))
        else:
            result.append(f"{total:g}")
        i += consumed

    return " ".join(result)


def levenshtein_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def strip_uzbek_suffix(token: str) -> str:
    for suffix in ("dan", "ga", "ni", "si"):
        if len(token) > len(suffix) + 2 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def match_product(tokens: List[str], catalog: List[dict]) -> Tuple[Optional[str], bool]:
    """Return (product_id, is_exact_or_alias_match)."""
    # Pass 1: exact canonical or alias match (including suffix-stripped form)
    for tok in tokens:
        if tok in STOP_TOKENS or re.fullmatch(r"\d+(?:\.\d+)?", tok):
            continue
        candidates = (tok, strip_uzbek_suffix(tok))
        for prod in catalog:
            valid = {prod["id"]} | set(prod.get("aliases", []))
            if any(c in valid for c in candidates):
                return prod["id"], True

    # Pass 2: Levenshtein fuzzy match (distance <= 1 for short words, similarity >= 0.72)
    best_id: Optional[str] = None
    best_score = 0.0
    for tok in tokens:
        if tok in STOP_TOKENS or len(tok) < 3 or re.fullmatch(r"\d+(?:\.\d+)?", tok):
            continue
        stem = strip_uzbek_suffix(tok)
        for prod in catalog:
            pid = prod["id"]
            dist = levenshtein_distance(stem, pid)
            max_len = max(len(stem), len(pid))
            sim = 1.0 - (dist / max_len)
            if dist <= 1 or (max_len >= 5 and dist <= 2 and sim >= 0.72):
                if sim > best_score:
                    best_score = sim
                    best_id = pid
    return best_id, False


def detect_action(norm_text: str) -> str:
    if "?" in norm_text:
        return "invalid"
    tokens = norm_text.split()
    for cue in QUESTION_OR_CHATTER_CUES:
        if cue in tokens:
            return "invalid"

    # Priority 1: spoilage (check before sale because 'chirib ketdi' includes 'ketdi')
    for cue in SPOILAGE_CUES:
        if cue in norm_text:
            return "spoilage"

    # Priority 2: restock
    for cue in RESTOCK_CUES:
        if cue in norm_text:
            return "restock"

    # Priority 3: sale
    for cue in SALE_CUES:
        if cue in norm_text:
            return "sale"

    return "invalid"


def extract_quantity_kg(norm_text: str) -> Optional[float]:
    # Match kilograms
    kg_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:kg|kilo|kilogramm)\b", norm_text)
    if kg_match:
        return round(float(kg_match.group(1)), 4)

    # Match grams
    g_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:gramm|gram|gr|g)\b", norm_text)
    if g_match:
        return round(float(g_match.group(1)) / 1000.0, 4)

    return None


def extract_amount_uzs(norm_text: str) -> Optional[int]:
    # Match thousands shorthand: "45 ming", "45 mingga", "45 ming so'mga"
    ming_match = re.search(r"\b(\d+(?:\.\d+)?)\s*ming(?:ga|dan|lik)?\b", norm_text)
    if ming_match:
        return int(round(float(ming_match.group(1)) * 1000))

    # Match explicit UZS amounts: "68000 so'mga", "19000 som"
    som_match = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:so'm|som|sum)(?:ga|dan)?\b", norm_text)
    if som_match:
        val = float(som_match.group(1))
        return int(round(val))

    return None


def parse_uzbek_utterance(text: str, catalog: Optional[List[dict]] = None) -> ParseResult:
    """Parse one spoken Uzbek market phrase into a structured transaction record.

    Pipeline:
    1. Normalize script, punctuation, self-corrections, and split numbers.
    2. Convert spoken Uzbek numerals ('bir yarim', 'qirq besh') to numeric tokens.
    3. Detect action intent (spoilage -> restock -> sale) while rejecting questions/chatter.
    4. Match produce item (exact alias first, then Levenshtein fuzzy match) and extract kg + UZS.
    5. Flag missing fields so the UI confirmation card prompts the vendor before saving.
    """
    if catalog is None:
        catalog = load_catalog()

    norm = normalize_text(text)
    norm_with_nums = convert_spoken_numerals(norm)
    action = detect_action(norm_with_nums)

    if action == "invalid":
        return ParseResult(
            raw_text=text,
            normalized_text=norm_with_nums,
            action="invalid",
            product=None,
            qty_kg=None,
            amount_uzs=0,
            confidence="high",
            missing_fields=[],
        )

    tokens = norm_with_nums.split()
    product, exact_prod = match_product(tokens, catalog)
    qty_kg = extract_quantity_kg(norm_with_nums)
    amount_opt = extract_amount_uzs(norm_with_nums)
    amount_uzs = 0 if action == "spoilage" else (amount_opt or 0)

    missing: List[str] = []
    if product is None:
        missing.append("product")
    if qty_kg is None or qty_kg <= 0:
        missing.append("qty_kg")
    if action in ("sale", "restock") and amount_uzs <= 0:
        missing.append("amount_uzs")

    if missing:
        # Incomplete spoken phrase with missing core transaction fields -> mark invalid for auto-logging
        return ParseResult(
            raw_text=text,
            normalized_text=norm_with_nums,
            action="invalid" if len(missing) >= 2 else action,
            product=product,
            qty_kg=qty_kg,
            amount_uzs=amount_uzs,
            confidence="low",
            missing_fields=missing,
        )

    confidence = "high" if exact_prod else "medium"
    return ParseResult(
        raw_text=text,
        normalized_text=norm_with_nums,
        action=action,
        product=product,
        qty_kg=qty_kg,
        amount_uzs=amount_uzs,
        confidence=confidence,
        missing_fields=[],
    )
