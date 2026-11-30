import json
import sys
import time
from pathlib import Path

from curl_cffi import requests

ROOT = Path(__file__).resolve().parents[2]
STORES = json.loads((ROOT / "00_common/stores.json").read_text())
BASES = {k: v["base"] for k, v in STORES.items() if v["kind"] == "shopify"}


def pick(variants, store, on_sale):
    pool = [v for v in variants if v["store"] == store and v["available"] and 10 <= v["price"] <= 60
            and ((v["compare_at"] or 0) > v["price"]) == on_sale]
    return pool[0] if pool else None


def try_code(base, variant, code):
    s = requests.Session(impersonate="chrome")
    s.post(f"{base}/cart/add.js", json={"items": [{"id": variant["variant_id"], "quantity": 1}]}, timeout=60)
    s.get(f"{base}/discount/{code}?redirect=/cart.js", timeout=60)
    cart = s.get(f"{base}/cart.js", timeout=60).json()
    if not cart.get("item_count"):
        raise RuntimeError("empty cart")
    cut = cart.get("total_discount", 0) / 100
    titles = [a.get("title", "") for a in cart.get("cart_level_discount_applications", [])]
    for item in cart.get("items", []):
        titles += [d.get("discount_application", {}).get("title", "") for d in item.get("line_level_discount_allocations", [])]
    applied = cut > 0 and any(t.lower() == code.lower() for t in titles)
    return {"applied": applied, "discount": cut, "subtotal": cart.get("items_subtotal_price", 0) / 100,
            "pct": round(100 * cut / variant["price"], 1) if applied else 0.0}


def main():
    variants = json.loads((ROOT / "10_scrape/output/variants.json").read_text())
    candidates = json.loads((ROOT / "20_codes/input/candidates.json").read_text())
    old_path = ROOT / "20_codes/output/codes.json"
    old = {(c["store"], c["code"]): c for c in json.loads(old_path.read_text())} if old_path.exists() else {}
    out = []
    for store, base in BASES.items():
        full, sale = pick(variants, store, False), pick(variants, store, True)
        for code in candidates.get(store, []) + candidates.get("any", []):
            try:
                r_full = try_code(base, full, code) if full else None
                time.sleep(1)
                r_sale = try_code(base, sale, code) if sale else None
                time.sleep(1)
            except Exception as ex:
                print(f"{store} {code}: check failed ({type(ex).__name__}), keeping the last result", file=sys.stderr)
                if (store, code) in old:
                    out.append(old[(store, code)])
                continue
            row = {"store": store, "code": code,
                   "works": bool(r_full and r_full["applied"]),
                   "pct_full_price": r_full["pct"] if r_full else 0.0,
                   "stacks_with_sale": bool(r_sale and r_sale["applied"]),
                   "pct_on_sale": r_sale["pct"] if r_sale else 0.0,
                   "checked": time.strftime("%Y-%m-%d")}
            print(row, file=sys.stderr)
            out.append(row)
    (ROOT / "20_codes/output/codes.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
