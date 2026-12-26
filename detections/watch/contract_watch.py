"""Report when the SilentNet resolver contract points to a new domain.

Makes one read-only eth_call to Polygon. It never resolves or contacts the
domain it reads. Exit code: 0 unchanged, 1 new domain, 2 could not read.
"""

import json
import sys
import urllib.request

CONTRACT = "0x9c0a507300fd902787bb193d80fca5ce6e1bff9a"
GET_DOMAIN = "0xce6d41de"
KNOWN = {"thisisafalsepositive.st", "sltnnt.ru"}
URLS = ("https://polygon-bor-rpc.publicnode.com", "https://polygon.drpc.org")


def decode_string(result):
    """Decode an ABI-encoded string returned by eth_call."""
    raw = bytes.fromhex(result.removeprefix("0x"))
    if len(raw) < 64:
        raise ValueError("reply too short to hold a string")
    offset = int.from_bytes(raw[:32], "big")
    length = int.from_bytes(raw[offset : offset + 32], "big")
    value = raw[offset + 32 : offset + 32 + length]
    if len(value) != length:
        raise ValueError("string is truncated")
    return value.decode("utf-8")


def read_domain(url):
    call = {"to": CONTRACT, "data": GET_DOMAIN}
    body = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [call, "latest"]}
    request = urllib.request.Request(
        url,
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "User-Agent": "contract-watch"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return decode_string(json.load(response)["result"])


def main():
    for url in URLS:
        try:
            domain = read_domain(url)
        except (OSError, ValueError, KeyError) as error:
            print(f"{url}: {error}", file=sys.stderr)
            continue
        # ascii() keeps an attacker-chosen string from injecting terminal or CI commands
        if domain in KNOWN:
            print(f"unchanged: {ascii(domain)}")
            return 0
        print(f"NEW DOMAIN in contract: {ascii(domain)}")
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
