"""Swiss UID (CHE-123.456.788) parsing and modulo-11 validation. Pure functions, no network."""
from __future__ import annotations

import re

_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4)


def parse_uid(value: str) -> str:
    """Return the 9 digits of a UID given in any usual notation (CHE-116.281.710, CHE116281710, 116281710 MWST...).

    Raises ValueError when the text is not a UID shape. The check digit is not verified here: see is_valid_uid.
    """
    compact = re.sub(r"[^A-Za-z0-9]", "", str(value)).upper()
    match = re.match(r"^CHE(\d{9})(?:MWST|TVA|IVA|VAT|HR)?$", compact)
    if not match:
        raise ValueError(f"not a Swiss UID: {value!r}")
    return match.group(1)


def is_valid_uid(value: str) -> bool:
    """True when value has the UID shape and a correct modulo-11 check digit."""
    try:
        digits = parse_uid(value)
    except ValueError:
        return False
    total = sum(int(d) * w for d, w in zip(digits[:8], _WEIGHTS))
    check = 11 - (total % 11)
    if check == 11:
        check = 0
    return check != 10 and check == int(digits[8])


def format_uid(value: str) -> str:
    """Canonical display form CHE-116.281.710. Raises ValueError on a bad shape."""
    d = parse_uid(value)
    return f"CHE-{d[0:3]}.{d[3:6]}.{d[6:9]}"
