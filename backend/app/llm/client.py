"""Thin wrapper over the Anthropic SDK.

All functions degrade gracefully: if no API key is configured they return
``None`` so callers can fall back to deterministic heuristics. This keeps the
whole product demoable offline while using real Claude when a key is present.
"""

from __future__ import annotations

import re

from pydantic import BaseModel

from app.config import settings

_client = None


def _get_client():
    global _client
    if _client is None and settings.llm_enabled:
        import anthropic

        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


def llm_enabled() -> bool:
    return settings.llm_enabled


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d ()/-]{6,}\d)")


def pseudonymize(text: str) -> str:
    """Minimal PII masking applied before LLM calls when the GDPR toggle is on."""
    text = _EMAIL.sub("[EMAIL]", text)
    text = _PHONE.sub("[PHONE]", text)
    return text


def _maybe_pseudonymize(text: str) -> str:
    return pseudonymize(text) if settings.pseudonymize_before_llm else text


def parse_structured[T: BaseModel](
    model: str, system: str, user_text: str, schema: type[T]
) -> T | None:
    """Structured extraction via messages.parse(). Returns None if LLM disabled/failed."""
    client = _get_client()
    if client is None:
        return None
    try:
        resp = client.messages.parse(
            model=model,
            max_tokens=2000,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": _maybe_pseudonymize(user_text)}],
            output_format=schema,
        )
        return resp.parsed_output
    except Exception:  # noqa: BLE001 - any API/parse failure → heuristic fallback
        return None


def answer_with_citations(
    question: str, docs: list[dict]
) -> tuple[str, list[dict]] | None:
    """RAG answer. ``docs`` = [{case_id, claimant, document, page, text}].

    Passes each retrieved chunk as a citeable document block so the answer
    carries verifiable ``cited_text`` + source. Returns None if LLM disabled.
    """
    client = _get_client()
    if client is None:
        return None

    system = (
        "You are a legal-intelligence assistant for a mass-litigation (GDPR Art. 82) "
        "practice. Answer ONLY from the provided claim documents and cite them. "
        "If the documents do not contain the answer, say so plainly. Be concise."
    )
    content: list[dict] = []
    for d in docs:
        title = f"{d.get('claimant') or 'Claimant'} — {d.get('document') or 'document'}"
        content.append(
            {
                "type": "document",
                "source": {
                    "type": "text",
                    "media_type": "text/plain",
                    "data": _maybe_pseudonymize(d["text"]),
                },
                "title": title,
                "citations": {"enabled": True},
            }
        )
    content.append({"type": "text", "text": question})

    try:
        resp = client.messages.create(
            model=settings.rag_model,
            max_tokens=1500,
            system=system,
            messages=[{"role": "user", "content": content}],
        )
    except Exception:  # noqa: BLE001
        return None

    answer_parts: list[str] = []
    citations: list[dict] = []
    for block in resp.content:
        if block.type != "text":
            continue
        answer_parts.append(block.text)
        for cit in getattr(block, "citations", None) or []:
            idx = getattr(cit, "document_index", None)
            src = docs[idx] if idx is not None and idx < len(docs) else {}
            citations.append(
                {
                    "case_id": src.get("case_id", ""),
                    "claimant_name": src.get("claimant"),
                    "document": src.get("document"),
                    "page": src.get("page"),
                    "cited_text": getattr(cit, "cited_text", ""),
                }
            )
    return "".join(answer_parts).strip(), citations
