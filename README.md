# Speedcube prices

This site compares speedcube prices across stores after applying the largest discount recorded for each store and price type. The cart estimates the cost of an order with discounts, delivery, and tax.

| Stage | Code and outputs |
|---|---|
| `00_common/` | `stores.json` lists stores, catalog types, currencies, delivery estimates, and delivery charges. The three stages read this file. |
| `10_scrape/` | `code/scrape.py` pulls Shopify product variants and Cubezz listings, converts non-USD prices to US dollars, and writes `output/variants.json`. If a store pull returns no rows, the script uses the prior rows for the same store when available. |
| `20_codes/` | `code/verify_codes.py` tries the codes in `input/candidates.json` in Shopify carts using available full-price and sale items. The verifier writes the discount and whether the code applied on a sale item to `output/codes.json`. |
| `30_site/` | `code/build_site.py` matches products by title and attributes, applies the recorded discounts, and writes `docs/data.json`. The builder copies `code/index.html` to `docs/index.html`. |

## Run

Run from the project root. The refresh workflow uses Python 3.12.

```sh
python -m pip install curl_cffi rapidfuzz
python 10_scrape/code/scrape.py
python 20_codes/code/verify_codes.py
python 30_site/code/build_site.py
python -m http.server --directory docs 8000
```

Open `http://localhost:8000/` after starting the server. GitHub Actions runs `.github/workflows/refresh.yml` daily and on manual dispatch. The workflow commits the changed catalog and discount files and the site files under `docs/` and pushes the commit to the repository. The checked-in site files are in [`docs/`](docs/).

## Data sources

- Catalogs come from the stores in `00_common/stores.json`. [SpeedCubeShop](https://speedcubeshop.com) · [TheCubicle](https://www.thecubicle.com) · [iCubeMart](https://www.icubemart.com) · [Cubezz](https://www.cubezz.com) · [Cubing Out Loud](https://www.cubingoutloud.com) · [CubosCubik](https://cuboscubik.com) · [CubeIn](https://cubein.cn)
- ExchangeRate-API supplies currency conversion rates. Shopify carts supply the observed discount amounts for codes from the local candidate list. [ExchangeRate-API USD rates](https://open.er-api.com/v6/latest/USD)
- The site cites the stores' delivery pages and the r/Cubers where-to-buy wiki for US delivery estimates.
