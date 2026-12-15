"""Minimal SOAP client for https://www.uid-wse.admin.ch/V5.0/PublicServices.svc (no key, no login).

The public service is rate limited by the Federal Statistical Office: keep calls sparse and cache results.
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from .models import Company
from .uid import format_uid, parse_uid

ENDPOINT = "https://www.uid-wse.admin.ch/V5.0/PublicServices.svc"
_SOAP = "http://schemas.xmlsoap.org/soap/envelope/"
_TNS = "http://www.uid.admin.ch/xmlns/uid-wse"
_W5 = "http://www.uid.admin.ch/xmlns/uid-wse/5"
_SHARED = "http://www.uid.admin.ch/xmlns/uid-wse-shared/2"
_ECH97 = "http://www.ech.ch/xmlns/eCH-0097/5"

Transport = Callable[[str, bytes], Tuple[int, bytes]]


class UidRegisterError(RuntimeError):
    """Transport failure, HTTP error or an unreadable answer."""


def build_search_envelope(name: str, max_records: int = 10) -> bytes:
    env = ET.Element(f"{{{_SOAP}}}Envelope")
    body = ET.SubElement(env, f"{{{_SOAP}}}Body")
    action = ET.SubElement(body, f"{{{_TNS}}}Search")
    params = ET.SubElement(action, f"{{{_TNS}}}searchParameters")
    entity = ET.SubElement(params, f"{{{_W5}}}uidEntitySearchParameters")
    ET.SubElement(entity, f"{{{_W5}}}organisationName").text = name
    config = ET.SubElement(action, f"{{{_TNS}}}config")
    ET.SubElement(config, f"{{{_SHARED}}}searchMode").text = "Normal"
    ET.SubElement(config, f"{{{_SHARED}}}maxNumberOfRecords").text = str(max_records)
    return ET.tostring(env, encoding="utf-8", xml_declaration=True)


def build_get_by_uid_envelope(uid: str) -> bytes:
    env = ET.Element(f"{{{_SOAP}}}Envelope")
    body = ET.SubElement(env, f"{{{_SOAP}}}Body")
    action = ET.SubElement(body, f"{{{_TNS}}}GetByUID")
    parent = ET.SubElement(action, f"{{{_TNS}}}uid")
    ET.SubElement(parent, f"{{{_ECH97}}}uidOrganisationIdCategorie").text = "CHE"
    ET.SubElement(parent, f"{{{_ECH97}}}uidOrganisationId").text = parse_uid(uid)
    return ET.tostring(env, encoding="utf-8", xml_declaration=True)


def _local(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _first(el: ET.Element, name: str) -> str:
    for child in el.iter():
        if _local(child) == name and child.text:
            return child.text.strip()
    return ""


def _company(el: ET.Element, score: Optional[int] = None) -> Company:
    digits = _first(el, "uidOrganisationId")
    vat_status = _first(el, "vatStatus")
    return Company(
        uid=format_uid("CHE" + digits) if digits else "",
        name=_first(el, "organisationName"),
        legal_form_code=_first(el, "legalForm"),
        street=_first(el, "street"),
        house_number=_first(el, "houseNumber"),
        postal_code=_first(el, "swissZipCode"),
        town=_first(el, "town"),
        canton=_first(el, "cantonAbbreviation"),
        active=_first(el, "uidregPublicStatus") == "1",
        vat_registered=(vat_status == "2") if vat_status else None,
        score=score,
    )


def parse_search(payload: bytes) -> List[Company]:
    root = ET.fromstring(payload)
    rows = []
    for item in (e for e in root.iter() if _local(e) == "uidEntitySearchResultItem"):
        rating = _first(item, "rating")
        rows.append(_company(item, int(rating) if rating.isdigit() else None))
    return rows


def parse_get_by_uid(payload: bytes) -> Optional[Company]:
    root = ET.fromstring(payload)
    orgs = [e for e in root.iter() if _local(e) == "organisationType"]
    return _company(orgs[0]) if orgs else None


def _post(operation: str, payload: bytes, timeout: float = 30.0) -> Tuple[int, bytes]:
    req = Request(
        ENDPOINT,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": f'"http://www.uid.admin.ch/xmlns/uid-wse/IPublicServices/{operation}"',
            "User-Agent": "swiss-uid-register/0.1 (+https://devlo.ch)",
        },
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except HTTPError as exc:
        return exc.code, exc.read()
    except URLError as exc:
        raise UidRegisterError(f"transport error: {type(exc.reason).__name__}") from exc


class UidRegisterClient:
    """Search and look up Swiss companies. Pass `transport` to stub the network in tests."""

    def __init__(self, transport: Optional[Transport] = None) -> None:
        self._transport = transport or _post

    def _call(self, operation: str, payload: bytes) -> bytes:
        status, body = self._transport(operation, payload)
        if status != 200:
            raise UidRegisterError(f"UID register answered HTTP {status}")
        return body

    def search(self, name: str, max_records: int = 10) -> List[Company]:
        """Companies whose name matches, best score first as returned by the register."""
        if not name.strip():
            raise ValueError("name is empty")
        return parse_search(self._call("Search", build_search_envelope(name, max_records)))

    def get(self, uid: str) -> Optional[Company]:
        """The company for an exact UID, or None when the register has no such entity."""
        try:
            return parse_get_by_uid(self._call("GetByUID", build_get_by_uid_envelope(uid)))
        except ET.ParseError as exc:
            raise UidRegisterError("unreadable answer") from exc
