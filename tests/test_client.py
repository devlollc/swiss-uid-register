import pytest
from swiss_uid_register import UidRegisterClient, UidRegisterError

GET = b"""<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><GetByUIDResponse xmlns="http://www.uid.admin.ch/xmlns/uid-wse"><GetByUIDResult><organisationType><organisation xmlns="http://www.ech.ch/xmlns/eCH-0108/5"><organisationIdentification xmlns="http://www.ech.ch/xmlns/eCH-0098/5"><uid xmlns="http://www.ech.ch/xmlns/eCH-0097/5"><uidOrganisationIdCategorie>CHE</uidOrganisationIdCategorie><uidOrganisationId>116281710</uidOrganisationId></uid><organisationName xmlns="http://www.ech.ch/xmlns/eCH-0097/5">Nestle S.A.</organisationName><legalForm xmlns="http://www.ech.ch/xmlns/eCH-0097/5">0302</legalForm></organisationIdentification><address xmlns="http://www.ech.ch/xmlns/eCH-0098/5"><street>Avenue Nestle</street><houseNumber>55</houseNumber><town>Vevey</town><swissZipCode>1800</swissZipCode><cantonAbbreviation>VD</cantonAbbreviation></address></organisation><uidregInformation xmlns="http://www.ech.ch/xmlns/eCH-0108/5"><uidregPublicStatus>1</uidregPublicStatus></uidregInformation><vatRegisterInformation xmlns="http://www.ech.ch/xmlns/eCH-0108/5"><vatStatus>2</vatStatus></vatRegisterInformation></organisationType></GetByUIDResult></GetByUIDResponse></s:Body></s:Envelope>"""
EMPTY = b"""<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><GetByUIDResponse xmlns="http://www.uid.admin.ch/xmlns/uid-wse"/></s:Body></s:Envelope>"""
SEARCH = GET.replace(b"organisationType", b"uidEntitySearchResultItem").replace(b"<GetByUIDResult>", b"<SearchResult>").replace(b"</GetByUIDResult>", b"</SearchResult>") .replace(b"<uidregInformation", b"<rating xmlns=\"http://www.uid.admin.ch/xmlns/uid-wse/5\">90</rating><uidregInformation")


def test_get_parses_company_and_sends_uid():
    seen = []
    client = UidRegisterClient(lambda op, body: (seen.append((op, body)) or (200, GET)))
    c = client.get("CHE-116.281.710")
    assert (c.uid, c.name, c.town, c.canton, c.active, c.vat_registered) == ("CHE-116.281.710", "Nestle S.A.", "Vevey", "VD", True, True)
    assert c.address == "Avenue Nestle 55, 1800 Vevey"
    assert seen[0][0] == "GetByUID" and b"116281710" in seen[0][1]


def test_get_unknown_returns_none():
    assert UidRegisterClient(lambda op, b: (200, EMPTY)).get("CHE-116.281.710") is None


def test_search_parses_rows_with_score():
    rows = UidRegisterClient(lambda op, b: (200, SEARCH)).search("Nestle")
    assert len(rows) == 1 and rows[0].score == 90 and rows[0].name == "Nestle S.A."


def test_http_error_and_bad_input():
    with pytest.raises(UidRegisterError):
        UidRegisterClient(lambda op, b: (429, b"")).search("x")
    with pytest.raises(ValueError):
        UidRegisterClient(lambda op, b: (200, EMPTY)).search("  ")
    with pytest.raises(ValueError):
        UidRegisterClient(lambda op, b: (200, EMPTY)).get("nope")
