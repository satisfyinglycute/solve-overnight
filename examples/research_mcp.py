"""Reproduce five public Solve Overnight research queries. No account or extra packages."""
import json
from urllib.request import Request, urlopen

ENDPOINT = "https://solveovernight.org/api/v1/mcp"
CASES = [
    ("list_investigations", {"area": "history", "limit": 2}),
    ("get_investigation", {"mission": "sky-bloemfontein"}),
    ("read_discovery_ledger", {"id": "manas-identity-check"}),
    ("get_task", {"challenge": "loop-01", "minutes": 5}),
    ("get_result", {"id": "f827f515466da1bb9a9a25b5607a67bc"}),
]


def request(index, method, params):
    payload = {"jsonrpc": "2.0", "id": index, "method": method, "params": params}
    req = Request(ENDPOINT, data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json",
                           "Accept": "application/json, text/event-stream"})
    with urlopen(req, timeout=25) as response:
        data = json.load(response)
    if data.get("id") != index or "error" in data or data["result"].get("isError"):
        raise RuntimeError(f"Check failed for request {index}")
    return data["result"]


def main():
    tools = request(0, "tools/list", {})["tools"]
    names = {t["name"] for t in tools if t.get("annotations", {}).get("readOnlyHint") is True}
    for i, (name, args) in enumerate(CASES, start=1):
        if name not in names:
            raise RuntimeError(f"{name} is missing or no longer read-only")
        result = request(i, "tools/call", {"name": name, "arguments": args})["structuredContent"]
        if name == "list_investigations":
            show = [m["title"] for m in result["missions"]]
        elif name == "get_investigation":
            show = {k: result["mission"][k] for k in ("title", "question", "source")}
        elif name == "read_discovery_ledger":
            show = {k: result["record"][k] for k in ("title", "cited", "candidate", "status")}
        elif name == "get_task":
            show = {k: result[k] for k in ("title", "minutes", "rules", "data")}
        else:
            show = {k: result[k] for k in ("id", "challenge", "unitScore")}
        print(f"{i}. {name}\n{json.dumps(show, indent=2, ensure_ascii=True)}")


if __name__ == "__main__":
    main()
