# Speedcube prices

Compare speedcube prices across stores after applying the best verified discount for each offer.

## Screenshot

![Price comparison for MoYu speedcubes available at multiple stores](docs/images/price-comparison.png)

## Use

- Open the [live price comparison](https://bryceaspringfield.github.io/speedcube-prices/).
- Search by product name and filter by stock, delivery time, or number of stores.
- Check which discount codes work on full-price or sale items.
- Estimate a cart total with discounts, delivery charges, and U.S. sales tax.

## Run locally

Serve the checked-in site, then open `http://localhost:8000/`.

```sh
python3 -m http.server --directory docs 8000
```

The [refresh workflow](.github/workflows/refresh.yml) collects catalogs, tests discount codes, and rebuilds the site. The workflow runs daily and on manual dispatch.

## Repository layout

| Folder | Contents |
| --- | --- |
| `00_common/` | Store list, currencies, and delivery estimates |
| `10_scrape/` | Catalog collection and currency conversion |
| `20_codes/` | Candidate discount codes and cart checks |
| `30_site/` | Product matching, discount calculation, and HTML template |
| `docs/` | Published site and price data |

## Sources

- Catalogs from SpeedCubeShop, TheCubicle, iCubeMart, Cubezz, Cubing Out Loud, CubosCubik, and CubeIn. [Store configuration](00_common/stores.json)
- Shopify carts for discount checks and ExchangeRate-API for currency conversion.

## License

- [PolyForm Noncommercial 1.0.0](LICENSE.md): people, nonprofits, schools, public research, and government bodies may use, copy, change, and share it; commercial use is not allowed.
- Credit is appreciated but not required.
- The license covers this repository's code. Data gathered from other sites stays with its sources.
