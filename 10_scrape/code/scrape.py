import json
import sys
import time
from pathlib import Path

from curl_cffi import requests

STORES = {"speedcubeshop": "https://speedcubeshop.com", "thecubicle": "https://www.thecubicle.com"}
OUT = Path(__file__).resolve().parents[1] / "output"


def fetch(base):
    products, page = [], 1
    while True:
        r = requests.get(f"{base}/products.json?limit=250&page={page}", impersonate="chrome", timeout=60)
        r.raise_for_status()
        batch = r.json()["products"]
        if not batch:
            return products
        products += batch
        page += 1
        time.sleep(1)


def rows(store, base, products):
    for p in products:
        for v in p["variants"]:
            yield {
                "store": store,
                "product_id": p["id"],
                "variant_id": v["id"],
                "title": p["title"],
                "variant": "" if v["title"] == "Default Title" else v["title"],
                "vendor": p.get("vendor", ""),
                "type": p.get("product_type", ""),
                "tags": p.get("tags", []),
                "price": float(v["price"]),
                "compare_at": float(v["compare_at_price"]) if v.get("compare_at_price") else None,
                "available": bool(v.get("available")),
                "url": f"{base}/products/{p['handle']}?variant={v['id']}",
                "image": (p.get("images") or [{}])[0].get("src", ""),
            }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for store, base in STORES.items():
        products = fetch(base)
        r = list(rows(store, base, products))
        print(f"{store}: {len(products)} products, {len(r)} variants", file=sys.stderr)
        all_rows += r
    (OUT / "variants.json").write_text(json.dumps(all_rows))


if __name__ == "__main__":
    main()
