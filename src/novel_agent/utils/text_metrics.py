from __future__ import annotations

import re


def estimate_text_units(text: str) -> int:
    """Estimate mixed Chinese/Latin text length for chapter-size control.

    - Counts each CJK character as one unit.
    - Counts each Latin alnum token as one unit.
    """

    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin_words = len(re.findall(r"[A-Za-z0-9_]+", text))
    return cjk_chars + latin_words
