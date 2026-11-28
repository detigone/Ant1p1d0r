import re
import unicodedata


ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff"), None)


def normalize_text(value: str) -> str:
    """Normalize text for detection without changing the original Discord message."""
    value = unicodedata.normalize("NFKC", value).translate(ZERO_WIDTH)
    value = value.casefold()
    value = re.sub(r"(.)\1{4,}", r"\1\1\1", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()
