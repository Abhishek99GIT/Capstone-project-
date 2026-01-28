import re
from typing import Tuple

def normalize_name(name: str) -> Tuple[str, str]:
    parts = name.strip().lower().split()
    if len(parts) < 2:
        raise ValueError("Name must have first and last name")
    first = parts[0]
    last = parts[-1]
    return first, last

def clean_text(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()
