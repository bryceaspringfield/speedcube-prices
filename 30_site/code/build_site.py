import json
import re
import time
from pathlib import Path

from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[2]
STORES = json.loads((ROOT / "00_common/stores.json").read_text())
DROP = re.compile(r"\[[^\]]*\]|\([^)]*\)|\b(pre-?order|new|sale|speed ?cube|magn[eé]tic[oa]?|version|edition)\b", re.I)
ACCESSORY = {"sticker", "stickers", "lube", "lubricant", "case", "bag", "spring", "springs", "replacement", "keychain",
             "stand", "timer", "mat", "piece", "pieces", "parts", "screw", "screws", "magnets", "tiles", "shirt", "hat"}
FEATURES = {"uv": r"\buv\b", "maglev": r"mag-?lev", "ballcore": r"ball-?core", "20magnet": r"20-?magnet",
            "picube": r"picube", "se": r"\bse\b", "tiled": r"\btiled\b", "metallic": r"metallic"}


def key(title):
    return [w for w in re.sub(r"[^a-z0-9 ]+", " ", DROP.sub(" ", title.lower())).split() if w != "m"]


def model(words):
    out = set()
    for w in words:
        m = re.fullmatch(r"(\d+)x\1x\1", w)
        if m:
            w = f"{m.group(1)}x{m.group(1)}"
        if re.search(r"\d", w) or (len(w) == 1 and w != "m"):
            out.add(w)
    return frozenset(out)


def magnetic(title):
    t = title.lower()
    return bool(re.search(r"\bmagn[eé]tic[oa]?\b|\bmgc\d?\b|\bm\b|\d+m\b|\b[a-z]+m\b(?=.*\d)", t)) and not re.search(r"non-?magnetic", t)


def signature(title):
    words = key(title)
    return (frozenset(w for w in words if w in ACCESSORY), model(words), magnetic(title),
            frozenset(k for k, pat in FEATURES.items() if re.search(pat, title.lower())))


def best_code(codes, store, on_sale):
    usable = [c for c in codes if c["store"] == store and c["works"] and (not on_sale or c["stacks_with_sale"])]
    if not usable:
        return None
    c = max(usable, key=lambda c: c["pct_on_sale"] if on_sale else c["pct_full_price"])
    return {"code": c["code"], "pct": c["pct_on_sale"] if on_sale else c["pct_full_price"]}


def products(variants, store):
    out = {}
    for v in variants:
        if v["store"] != store:
            continue
        p = out.setdefault(v["product_id"], {**v, "variants": []})
        p["variants"].append(v)
        cheapest = min(p["variants"], key=lambda x: x["price"])
        p["price"], p["compare_at"], p["url"] = cheapest["price"], cheapest["compare_at"], cheapest["url"]
        p["available"] = any(x["available"] for x in p["variants"])
    return list(out.values())


def main():
    variants = json.loads((ROOT / "10_scrape/output/variants.json").read_text())
    codes = json.loads((ROOT / "20_codes/output/codes.json").read_text())

    def offer(p, store):
        on_sale = (p.get("compare_at") or 0) > p["price"]
        code = best_code(codes, store, on_sale)
        final = round(p["price"] * (1 - (code["pct"] if code else 0) / 100), 2)
        return {"store": store, "title": p["title"], "url": p["url"], "price": p["price"], "on_sale": on_sale,
                "compare_at": p.get("compare_at"), "code": code, "final": final, "available": p["available"]}

    groups, names = [], []
    for store in STORES:
        claimed = set()
        for p in products(variants, store):
            name = " ".join(sorted(key(p["title"])))
            sig = signature(p["title"])
            best = None
            for _, score, g in process.extract(name, names, scorer=fuzz.token_sort_ratio, score_cutoff=90, limit=8):
                grp = groups[g]
                if store in grp["stores"] or g in claimed or grp["sig"] != sig:
                    continue
                if best is None or score > best[0]:
                    best = (score, g)
            if best:
                grp = groups[best[1]]
                claimed.add(best[1])
            else:
                grp = {"title": p["title"], "image": p["image"], "sig": sig, "stores": set(), "offers": []}
                groups.append(grp)
                names.append(name)
            grp["stores"].add(store)
            grp["offers"].append(offer(p, store))
            if not grp["image"]:
                grp["image"] = p["image"]
    rows = [{"title": g["title"], "image": g["image"], "offers": sorted(g["offers"], key=lambda o: o["final"])}
            for g in groups]
    stores = {k: {kk: v[kk] for kk in ("name", "currency", "days", "free_from", "flat")} for k, v in STORES.items()}
    data = {"updated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "stores": stores, "codes": codes,
            "rows": rows}
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/data.json").write_text(json.dumps(data, separators=(",", ":")))
    (ROOT / "docs/index.html").write_text((ROOT / "30_site/code/index.html").read_text())
    multi = sum(len({o["store"] for o in r["offers"]}) > 1 for r in rows)
    print(len(rows), "products,", multi, "sold at 2 or more stores")


if __name__ == "__main__":
    main()
