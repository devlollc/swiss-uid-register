from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Company:
    """One organisation as published in the UID register."""

    uid: str
    name: str
    legal_form_code: str = ""
    street: str = ""
    house_number: str = ""
    postal_code: str = ""
    town: str = ""
    canton: str = ""
    active: bool = False
    vat_registered: Optional[bool] = None
    score: Optional[int] = None

    @property
    def address(self) -> str:
        line = " ".join(p for p in (self.street, self.house_number) if p)
        place = " ".join(p for p in (self.postal_code, self.town) if p)
        return ", ".join(p for p in (line, place) if p)
