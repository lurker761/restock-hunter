import json
import os
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = Path(__file__).resolve().parent
CONFIG = json.loads(
    (BASE / "config.json").read_text(encoding="utf-8")
)
STATE_FILE = BASE / "state.json"


def load_state():
    try:
        return json.loads(
            STATE_FILE.read_text(encoding="utf-8")
        )
    except Exception:
        return {}


def save_state(state):
    STATE_FILE.write_text(
        json.dumps(state, indent=2),
        encoding="utf-8"
    )


def fetch(url):
    req = Request(url, headers={
        "User-Agent": CONFIG.get(
            "user_agent", "Mozilla/5.0"
        ),
        "Accept": "application/json,text/html"
    })

    with urlopen(
        req,
        timeout=CONFIG.get("request_timeout_seconds", 25)
    ) as response:
        return response.read().decode(
            "utf-8", errors="ignore"
        )


def check_shopify(product):
    product_url = product["url"].split("?")[0].rstrip("/")
    endpoint = product_url + ".js"

    variant_id = int(product["variant_id"])

    data = json.loads(fetch(endpoint))

    for variant in data.get("variants", []):
        if int(variant["id"]) == variant_id:
            available = variant.get("available")

            if available is True:
                return "in_stock", variant["title"]

            if available is False:
                return "out_of_stock", variant["title"]

            raise ValueError("Missing Shopify availability")

    raise ValueError(
        f"Variant {variant_id} not found in Shopify data"
    )


def classify(html, product):
    body = re.sub(
        r"<script\b.*?</script>|<style\b.*?</style>",
        " ",
        html,
        flags=re.I | re.S
    )

    body = re.sub(r"<[^>]+>", " ", body)
    body = re.sub(r"\s+", " ", body).lower()

    out_terms = [
        x.lower()
        for x in product.get("out_of_stock_text", [])
    ]

    in_terms = [
        x.lower()
        for x in product.get("in_stock_text", [])
    ]

    out_hits = [x for x in out_terms if x in body]
    in_hits = [x for x in in_terms if x in body]

    if out_hits and not in_hits:
        return "out_of_stock", out_hits

    if in_hits and not out_hits:
        return "in_stock", in_hits

    return "unknown", in_hits + out_hits


def notify(message, url):
    topic = os.environ.get("NTFY_TOPIC", "").strip()

    if not topic:
        print("ERROR: NTFY_TOPIC is missing", file=sys.stderr)
        return False

    req = Request(
        "https://ntfy.sh/" + topic,
        data=(message + "\n" + url).encode(),
        headers={
            "Title": "Restock Hunter",
            "Priority": "urgent",
            "Tags": "shopping_cart"
        },
        method="POST"
    )

    try:
        with urlopen(req, timeout=15) as response:
            response.read()

        print("Notification sent:", message)
        return True

    except Exception as e:
        print(
            "Notification failed:",
            e,
            file=sys.stderr
        )
        return False


def main():
    state = load_state()
    changed = False
    errors = False

    for product in CONFIG.get("products", []):

        if not product.get("enabled", False):
            continue

        name = product.get("name", "Product")
        url = product["url"]

        # Use variant ID as part of the state key.
        # This keeps individual shades independent.
        if product.get("store") == "swissbeauty":
            key = f"{url}#variant={product['variant_id']}"
        else:
            key = url

        try:
            if product.get("store") == "swissbeauty":
                status, evidence = check_shopify(product)
            else:
                html = fetch(url)
                status, evidence = classify(html, product)

            old = state.get(key)

            print(
                f"{name}: {status} "
                f"(evidence={evidence})"
            )

            if status == "in_stock" and old != "in_stock":

                should_notify = (
                    old is not None
                    or CONFIG.get("notify_on_first_check", False)
                )

                if should_notify:
                    if not notify(
                        f"Restock alert: {name} is back in stock!",
                        url
                    ):
                        errors = True
                        continue

            state[key] = status
            changed = True

        except Exception as e:
            errors = True
            print(
                f"{name}: check failed: {e}",
                file=sys.stderr
            )

    if changed:
        save_state(state)

    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
