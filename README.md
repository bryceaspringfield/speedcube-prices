# Speedcube prices

Prices at SpeedCubeShop and TheCubicle side by side, each after the best discount code that works on it. A code
counts on a sale item only when the store applies it on top of the sale price.

- `10_scrape`: pulls both stores' catalogs.
- `20_codes`: tries each code in `20_codes/input/candidates.json` in a real cart, once with a full-price item and
  once with a sale item, and records whether it applies and by how much.
- `30_site`: matches products across the stores and writes the page in `docs/`.

A GitHub Actions job reruns all three each night.
