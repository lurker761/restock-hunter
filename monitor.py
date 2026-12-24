import json, os, re, sys, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = Path(__file__).resolve().parent
CONFIG = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
STATE_FILE = BASE / "state.json"

def load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")

def fetch(url):
    req = Request(url, headers={
        "User-Agent": CONFIG.get("user_agent", "Mozilla/5.0"),
        "Accept": "text/html,application/xhtml+xml"
    })
    with urlopen(req, timeout=CONFIG.get("request_timeout_seconds", 20)) as r:
        return r.read().decode("utf-8", errors="ignore")

def classify(html, product):
    # Basic heuristic only. Product pages that render stock with JavaScript
    # may need a store-specific detector or a manually configured selector.
    body = re.sub(r"<script\\b.*?</script>|<style\\b.*?</style>", " ", html,
                  flags=re.I | re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    body = re.sub(r"\\s+", " ", body).lower()
    out_terms = [x.lower() for x in product.get("out_of_stock_text", [])]
    in_terms = [x.lower() for x in product.get("in_stock_text", [])]
    out_hits = [x for x in out_terms if x in body]
    in_hits = [x for x in in_terms if x in body]
    if out_hits and not in_hits:
        return "out_of_stock", out_hits
    if in_hits and not out_hits:
        return "in_stock", in_hits
    if in_hits and out_hits:
        # Conflicting page-wide text is ambiguous; do not trigger a false alarm.
        return "unknown", in_hits + out_hits
    return "unknown", []

def notify(message, url):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if topic:
        req = Request(
            "https://ntfy.sh/" + topic,
            data=(message + "\n" + url).encode(),
            headers={"Title": "Restock Hunter", "Priority": "urgent",
                     "Tags": "shopping_cart"},
            method="POST"
        )
        try:
            urlopen(req, timeout=15).read()
        except Exception as e:
            print("ntfy notification failed:", e, file=sys.stderr)
    print(message, url)

def main():
    state = load_state()
    changed = False
    for p in CONFIG.get("products", []):
        if not p.get("enabled", False):
            continue
        name, url = p.get("name", "Product"), p["url"]
        try:
            html = fetch(url)
            status, evidence = classify(html, p)
            old = state.get(url)
            print(f"{name}: {status} (evidence={evidence})")
            if status == "in_stock" and old != "in_stock":
                if old is not None or CONFIG.get("notify_on_first_check", False):
                    notify(f"Possible restock: {name}", url)
            state[url] = status
            changed = True
        except (HTTPError, URLError, TimeoutError, Exception) as e:
            print(f"{name}: check failed: {e}", file=sys.stderr)
    if changed:
        save_state(state)

if __name__ == "__main__":
    main()
