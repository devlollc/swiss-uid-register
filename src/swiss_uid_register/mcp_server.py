"""Minimal stdio MCP server (JSON-RPC 2.0, newline-delimited) over the UID register client.

Standard library only. Tools: search_swiss_company, get_swiss_company_by_uid.
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict
from typing import Any, Callable, Dict, Optional, TextIO

from . import __version__
from .client import UidRegisterClient, UidRegisterError
from .uid import format_uid, is_valid_uid

PROTOCOL_VERSION = "2025-06-18"

TOOLS = [
    {
        "name": "search_swiss_company",
        "description": (
            "Search Swiss companies by name in the federal UID register (public data, no key). "
            "Fuzzy: treat hits as candidates and confirm with get_swiss_company_by_uid."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Company name or part of it"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 25, "default": 10},
            },
            "required": ["name"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": True},
    },
    {
        "name": "get_swiss_company_by_uid",
        "description": (
            "Look up one Swiss company by UID (CHE-123.456.789): legal name, legal form code, "
            "address, canton, active flag, VAT registration. Validates the check digit first."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"uid": {"type": "string", "description": "UID / CHE / IDE number"}},
            "required": ["uid"],
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": True},
    },
]


def _company(c: Any) -> Dict[str, Any]:
    d = asdict(c)
    d["address"] = c.address
    return d


def call_tool(client: UidRegisterClient, name: str, args: Dict[str, Any]) -> Any:
    if name == "search_swiss_company":
        n = max(1, min(int(args.get("max_results") or 10), 25))
        return [_company(c) for c in client.search(str(args.get("name", "")), n)]
    if name == "get_swiss_company_by_uid":
        uid = str(args.get("uid", ""))
        if not is_valid_uid(uid):
            raise ValueError("not a valid UID (check digit failed)")
        c = client.get(format_uid(uid))
        return _company(c) if c else None
    raise KeyError(name)


def handle(client: UidRegisterClient, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:  # notification
        return None

    def ok(result: Any) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    def err(code: int, text: str) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}

    if method == "initialize":
        return ok({
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "swiss-uid-register", "version": __version__},
        })
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            data = call_tool(client, params.get("name", ""), params.get("arguments") or {})
        except KeyError:
            return err(-32602, "unknown tool")
        except (ValueError, UidRegisterError) as exc:
            return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
        except Exception as exc:  # network etc.: never leak internals
            return ok({"content": [{"type": "text", "text": type(exc).__name__}], "isError": True})
        return ok({"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]})
    return err(-32601, "method not found")


def serve(client: Optional[UidRegisterClient] = None, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    client = client or UidRegisterClient()
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        reply = handle(client, msg)
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> None:
    serve()


if __name__ == "__main__":
    main()
