import html
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from curl_cffi import requests

ROOT = Path(__file__).resolve().parents[2]
STORES = json.loads((ROOT / "00_common/stores.json").read_text())
OUT = ROOT / "10_scrape/output"


def get(url, **kw):
    for attempt in range(3):
        try:
            r = requests.get(url, impersonate="chrome", timeout=60, **kw)
            if r.status_code == 200:
                return r
        except Exception:
            pass
        time.sleep(3 * (attempt + 1))
    return None


def shopify(store, base):
    rows, page = [], 1
    while True:
        r = get(f"{base}/products.json?limit=250&page={page}")
        batch = r.json()["products"] if r else []
        if not batch:
            return rows
        for p in batch:
            for v in p["variants"]:
                rows.append({
                    "store": store, "product_id": p["id"], "variant_id": v["id"], "title": p["title"],
                    "variant": "" if v["title"] == "Default Title" else v["title"],
                    "price": float(v["price"]),
                    "compare_at": float(v["compare_at_price"]) if v.get("compare_at_price") else None,
                    "available": bool(v.get("available")),
                    "url": f"{base}/products/{p['handle']}?variant={v['id']}",
                    "image": (p.get("images") or [{}])[0].get("src", ""),
                })
        page += 1
        time.sleep(1)


def cubezz_page(url):
    r = get(url)
    if not r:
        return None
    t = r.text
    title = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
    price = re.search(r'id="ECS_GOODS_AMOUNT"[^>]*>\s*US\$\s*([0-9.,]+)', t)
    if not title or not price:
        return None
    old = re.search(r'class="(?:market_price|my_shop_price_market)[^"]*"[^>]*>\s*US\$\s*([0-9.,]+)', t)
    image = re.search(r'<meta property="og:image" content="([^"]+)"', t)
    sold_out = None
    return {"store": "cubezz", "product_id": url, "variant_id": url,
            "title": html.unescape(re.sub(r"<[^>]+>", "", title.group(1))).strip(), "variant": "",
            "price": float(price.group(1).replace(",", "")),
            "compare_at": float(old.group(1).replace(",", "")) if old else None,
            "available": not sold_out, "url": url, "image": image.group(1) if image else ""}


def cubezz(store, base):
    sitemap = get(f"{base}/sitemap.xml")
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", sitemap.text if sitemap else "") if "/Buy-" in u]
    with ThreadPoolExecutor(8) as pool:
        return [r for r in pool.map(cubezz_page, urls) if r]


KINDS = {"shopify": shopify, "cubezz": cubezz}


def usd_rates():
    r = get("https://open.er-api.com/v6/latest/USD")
    return r.json()["rates"] if r else {}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rates = usd_rates()
    old = json.loads((OUT / "variants.json").read_text()) if (OUT / "variants.json").exists() else []
    rows = []
    for store, meta in STORES.items():
        if meta["kind"] not in KINDS:
            continue
        got = KINDS[meta["kind"]](store, meta["base"])
        if not got:
            got = [r for r in old if r["store"] == store]
            print(f"{store}: pull failed, keeping {len(got)} rows from the last run", file=sys.stderr)
        else:
            print(f"{store}: {len(got)} variants", file=sys.stderr)
        rate = 1.0 if meta["currency"] == "USD" else rates.get(meta["currency"])
        if rate is None:
            print(f"{store}: no {meta['currency']} rate, skipped", file=sys.stderr)
            continue
        for r in got:
            r.setdefault("price_local", r["price"])
            r.setdefault("compare_at_local", r["compare_at"])
            r["currency"] = meta["currency"]
            r["price"] = round(r["price_local"] / rate, 2)
            r["compare_at"] = round(r["compare_at_local"] / rate, 2) if r["compare_at_local"] else None
        rows += got
    (OUT / "variants.json").write_text(json.dumps(rows))


if __name__ == "__main__":
    main()
