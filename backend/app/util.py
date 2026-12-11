from __future__ import annotations

import re
from datetime import date, datetime


def parse_date(value: str | None) -> date | None:
    """Parse ISO (YYYY-MM-DD) or German (DD.MM.YYYY) dates; None on failure."""
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", value)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    return None


def normalized_key(name: str) -> str:
    """Stable key for entity de-duplication across cases."""
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


def chunk_text(text: str, size: int = 180, overlap: int = 40) -> list[str]:
    """Split text into overlapping chunks on paragraph/word boundaries."""
    text = text.strip()
    if not text:
        return []
    words = text.split()
    chunks: list[str] = []
    step = max(1, size - overlap)
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + size])
        if chunk:
            chunks.append(chunk)
        i += step
    return chunks
