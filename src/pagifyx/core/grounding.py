"""Checks that a generated plan says nothing the website and the form do not support.

Two checks run on each reply. Numbers and emails in the copy must appear in the source text. Wording
must share words with the source unless the panel or tagline is marked as generated. The brand
name must always share words with the source. A failed check raises ValueError, which triggers the
model's retry.
"""

import re
from collections.abc import Iterable

from pagifyx.core.models import BrandText, Overview

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_THOUSANDS = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_WORD = re.compile(r"[^\W\d_]{4,}")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_STEM_LENGTH = 5
MIN_SUPPORT = 0.6
_LISTED = 8


def _canonical_number(number: str) -> str:
    """'1,000' and '1.000' are one thousand. '3,5' and '3.5' are three and a half."""
    if _THOUSANDS.fullmatch(number):
        return re.sub(r"[.,]", "", number)
    return number.replace(",", ".")


def _numbers(text: str) -> set[str]:
    return {_canonical_number(number) for number in _NUMBER.findall(text)}


def _stems(text: str) -> set[str]:
    return {word.casefold()[:_STEM_LENGTH] for word in _WORD.findall(text)}


def _fact_texts(overview: Overview, brand: BrandText) -> list[str]:
    """Every text where a number or email could appear: the brand fields and the panels."""
    return [brand.name, brand.tagline, *(f"{p.headline} {p.body}" for p in overview.panels)]


def unsupported_details(overview: Overview, brand: BrandText, sources: Iterable[str]) -> list[str]:
    """Numbers and email addresses in the plan's text that no source contains."""
    source_text = " ".join(sources)
    known_numbers = _numbers(source_text)
    known_emails = {email.lower() for email in _EMAIL.findall(source_text)}
    missing: list[str] = []
    for text in _fact_texts(overview, brand):
        missing.extend(sorted(_numbers(text) - known_numbers))
        missing.extend(email for email in _EMAIL.findall(text) if email.lower() not in known_emails)
    return missing


def _sentences(text: str) -> list[str]:
    return [sentence for sentence in _SENTENCE_END.split(text) if sentence.strip()]


def _missing_words(sentence: str, stems: set[str]) -> list[str]:
    """The words of `sentence` the source lacks, or none when enough words are supported."""
    words = _WORD.findall(sentence)
    if not words:
        return []
    missing = [word for word in words if word.casefold()[:_STEM_LENGTH] not in stems]
    supported = (len(words) - len(missing)) / len(words)
    return [] if supported >= MIN_SUPPORT else missing


def unsupported_wording(overview: Overview, brand: BrandText, sources: Iterable[str]) -> list[str]:
    """Words in copy that claims to come from the website but is not supported by the sources.

    Each sentence is scored on its own, so supported sentences cannot hide an invented one.
    """
    stems = _stems(" ".join(sources))
    checked = [brand.name]
    if not brand.generated:
        checked.append(brand.tagline)
    for panel in overview.panels:
        if not panel.generated:
            checked.extend([panel.headline, panel.body])
    missing: list[str] = []
    for text in checked:
        for sentence in _sentences(text):
            missing.extend(_missing_words(sentence, stems))
    return list(dict.fromkeys(missing))


def check_grounding(overview: Overview, brand: BrandText, sources: Iterable[str]) -> None:
    """Raise ValueError when the plan states a detail or wording that the sources do not support."""
    source_list = list(sources)
    missing = unsupported_details(overview, brand, source_list)
    if missing:
        listed = ", ".join(dict.fromkeys(missing))
        raise ValueError(f"Remove details that are not on the website or in the form: {listed}.")
    wording = unsupported_wording(overview, brand, source_list)
    if wording:
        listed = ", ".join(wording[:_LISTED])
        raise ValueError(
            'Set "generated" to true for wording that is not on the website, or use the '
            f"website's own words. Words not found: {listed}."
        )
