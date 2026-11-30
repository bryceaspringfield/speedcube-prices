import json
import re
import time
from pathlib import Path

from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[2]
DROP = re.compile(r"\[[^\]]*\]|\([^)]*\)|\b(pre-?order|new|sale|speed ?cube|magnetic|version|edition)\b", re.I)


def key(title):
    return re.sub(r"[^a-z0-9 ]+", " ", DROP.sub(" ", title.lower())).split()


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
        p["price"] = min(x["price"] for x in p["variants"])
        p["available"] = any(x["available"] for x in p["variants"])
    return list(out.values())


def main():
    variants = json.loads((ROOT / "10_scrape/output/variants.json").read_text())
    codes = json.loads((ROOT / "20_codes/output/codes.json").read_text())
    stores = ["speedcubeshop", "thecubicle"]
    lists = {s: products(variants, s) for s in stores}
    names = {s: [" ".join(sorted(key(p["title"]))) for p in lists[s]] for s in stores}

    def offer(p, store):
        on_sale = (p.get("compare_at") or 0) > p["price"]
        code = best_code(codes, store, on_sale)
        final = round(p["price"] * (1 - (code["pct"] if code else 0) / 100), 2)
        return {"store": store, "title": p["title"], "url": p["url"], "price": p["price"], "on_sale": on_sale,
                "compare_at": p.get("compare_at"), "code": code, "final": final, "available": p["available"]}

    rows, used = [], set()
    for i, p in enumerate(lists["speedcubeshop"]):
        hit = process.extractOne(names["speedcubeshop"][i], names["thecubicle"], scorer=fuzz.token_set_ratio,
                                 score_cutoff=92)
        row = {"title": p["title"], "image": p["image"], "offers": [offer(p, "speedcubeshop")]}
        if hit:
            q = lists["thecubicle"][hit[2]]
            used.add(hit[2])
            row["offers"].append(offer(q, "thecubicle"))
            row["match"] = round(hit[1])
        rows.append(row)
    for j, q in enumerate(lists["thecubicle"]):
        if j not in used:
            rows.append({"title": q["title"], "image": q["image"], "offers": [offer(q, "thecubicle")]})
    for r in rows:
        r["best"] = min(r["offers"], key=lambda o: (not o["available"], o["final"]))["store"]
    data = {"updated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "codes": codes, "rows": rows}
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/data.json").write_text(json.dumps(data))
    (ROOT / "docs/index.html").write_text((ROOT / "30_site/code/index.html").read_text())
    print(len(rows), "products,", sum(len(r["offers"]) == 2 for r in rows), "matched across stores")


if __name__ == "__main__":
    main()
