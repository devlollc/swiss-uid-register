# swiss-uid-register

Typed, dependency-free Python client for the Swiss **UID register** public web service (UID-PublicServices V5, Federal Statistical Office). No API key, no login.

- Search Swiss companies by name.
- Look up a company by UID (CHE number): legal name, legal form code, address, canton, active flag, VAT registration.
- Validate and format UID / IDE / IDI numbers (modulo-11 check digit) offline.

```python
from swiss_uid_register import UidRegisterClient, is_valid_uid

assert is_valid_uid("CHE-116.281.710")
client = UidRegisterClient()
company = client.get("CHE-116.281.710")
print(company.name, company.address, company.vat_registered)
for hit in client.search("Nestlé"):
    print(hit.uid, hit.name, hit.town)
```

```
pip install swiss-uid-register
```

Python 3.9+, standard library only. Tests stub the network (`UidRegisterClient(transport=...)`).

## Notes

- The service is public and rate limited by the Federal Statistical Office. Keep calls sparse and cache results.
- Name search is fuzzy: treat a hit as a candidate, then confirm with `get(uid)` and compare name and address before trusting it.
- This is an unofficial client. Data licence and terms belong to the Federal Statistical Office (uid.admin.ch).
- It does not cover Zefix (commercial register), which needs its own credentials.

## Why it exists

Built and maintained by [devlo](https://devlo.ch), a Swiss B2B outbound prospecting agency. We verify the legal entity behind every Swiss prospect against the UID register before any outreach, and this is the small public part of that tooling.

MIT licence.
