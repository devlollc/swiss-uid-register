import io
import json

from swiss_uid_register import UidRegisterClient
from swiss_uid_register.mcp_server import serve
from test_client import GET, SEARCH


def run(lines, payload):
    out = io.StringIO()
    client = UidRegisterClient(lambda op, b: (200, payload))
    serve(client, io.StringIO("\n".join(json.dumps(m) for m in lines) + "\n"), out)
    return [json.loads(x) for x in out.getvalue().splitlines()]


def test_handshake_and_tools():
    r = run([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ], GET)
    assert len(r) == 2 and r[0]["result"]["serverInfo"]["name"] == "swiss-uid-register"
    assert [t["name"] for t in r[1]["result"]["tools"]] == ["search_swiss_company", "get_swiss_company_by_uid"]


def test_get_and_search_and_errors():
    call = lambda i, n, a: {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": n, "arguments": a}}
    r = run([call(1, "get_swiss_company_by_uid", {"uid": "CHE-116.281.710"}),
             call(2, "get_swiss_company_by_uid", {"uid": "CHE-116.281.711"}),
             call(3, "nope", {})], GET)
    assert json.loads(r[0]["result"]["content"][0]["text"])["town"] == "Vevey"
    assert r[1]["result"]["isError"] is True
    assert r[2]["error"]["code"] == -32602
    s = run([call(1, "search_swiss_company", {"name": "Nestle"})], SEARCH)
    assert json.loads(s[0]["result"]["content"][0]["text"])[0]["score"] == 90
