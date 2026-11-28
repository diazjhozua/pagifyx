"""Untrusted text: website copy, pasted text, form fields, revision notes, and model output.

Each such string is cleaned, capped, and fenced before it reaches a prompt or the .docx.
Fencing makes it harder for a model to obey instructions hidden in the text. It does not stop
that on its own, so the checks in folds.py and grounding.py still decide what is accepted.
"""

import secrets
import unicodedata

# Copy limits. A plan that exceeds one is rejected, and the model gets one retry with the reason.
MAX_HEADLINE_WORDS = 6
MAX_BODY_WORDS = 40
MAX_COPY_CHARS = 400
MAX_PHRASE_CHARS = 160
MAX_PHRASES = 8
MAX_WHO_WE_ARE_CHARS = 600
MAX_CONTACT_CHARS = 200

# Limits for text the app accepts directly.
MAX_NOTE_CHARS = 1000
MAX_ALT_CHARS = 200
MAX_LANG_CHARS = 20
MAX_RETRY_NOTE_CHARS = 300


def clean_text(value: str) -> str:
    """Drop control and format characters (such as bidi overrides), then collapse whitespace."""
    kept = "".join(
        ch for ch in value if ch in "\n\t" or unicodedata.category(ch) not in {"Cc", "Cf"}
    )
    return " ".join(kept.split())


def clip(value: str, limit: int) -> str:
    """Clean `value` and cut it to at most `limit` characters."""
    return clean_text(value)[:limit].rstrip()


def fence(label: str, text: str) -> str:
    """Wrap untrusted text between BEGIN and END lines with a random id.

    The id is new on every call, so text inside cannot close the block by guessing the marker.
    """
    marker = secrets.token_hex(6)
    return f"BEGIN {label} {marker}\n{text}\nEND {label} {marker}"
