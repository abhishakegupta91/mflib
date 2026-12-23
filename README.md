# mflib

What do Indian mutual funds hold? `mflib` reads the monthly portfolios that fund houses (AMCs) publish on their own
websites and gives you one table, whatever the fund house's file looks like.

> **Early development.** Names may change before version 1.0.

## Install

With Python 3.10 or newer:

```bash
pip install mflib
```

## Use

```python
import mflib

portfolios = mflib.get_portfolios("SBI", "2026-11")  # one Portfolio per scheme
table = mflib.to_frame(portfolios)  # a pandas DataFrame

mflib.list_amcs()  # every fund house mflib knows
```

Some fund houses' sites refuse automated requests. Download their file in a browser and read it the same way:

```python
portfolios = mflib.read_file("NIMF-MONTHLY-PORTFOLIO-30-Nov-26.xls")
```

`read_file` takes `.xls`, `.xlsx` or a ZIP of them.

### What changed

What did each scheme buy and sell over 3 or 6 months?

```python
changes = mflib.get_changes("PPFAS", "2026-11", months=6)
changes.table.query(
    "action == 'new'"
)  # or "increased", "reduced", "exited", "unchanged", "unclear"
```

It compares **shares held**, not percentages, so a price move does not look like a trade. "unclear" means a split or bonus
looks likely; [say what it was](https://github.com/abhishakegupta91/mflib/blob/main/docs/USAGE.md#what-changed) and it is settled.

### The table

Columns and types are the same for every fund house. Write `table["isin"]`, since `table.isin` is a pandas method.

| Column | Meaning |
|---|---|
| `scheme` | Scheme name as printed |
| `as_of` | Date of the portfolio |
| `isin`, `name` | The security |
| `industry` | Industry for shares, credit rating for debt, as printed |
| `quantity` | Shares held, **not** adjusted for splits or bonuses. For debt the unit differs by fund house: compare market value |
| `market_value_lakh` | Market value in ₹ lakh |
| `weight_pct` | Percent of net assets: 4.39 means 4.39% |
| `section` | The heading the line stands under |
| `is_derivative` | True for futures and options. Some fund houses print them with the share's own ISIN, so leave them out when counting shares held |

Lines without an ISIN, such as cash and most repo, are not included, so weights add up to a little under 100.

Look at `portfolio.warnings` too: it lists doubts, such as an ISIN whose check digit is wrong.

### Fund houses

**[Usage for each fund house](https://github.com/abhishakegupta91/mflib/blob/main/docs/USAGE.md)**, with examples and what to download.

**Automatic**, with `get_portfolios`:

| Code | Fund house | November 2026 | Months found |
|---|---|---|---|
| `DSP` | DSP | 92 schemes | 2022 onwards |
| `FRANKLIN` | Franklin Templeton | 41 schemes | 2022 onwards |
| `MIRAE` | Mirae Asset | 101 schemes | 2022 onwards |
| `MOTILAL` | Motilal Oswal | 97 schemes | 2022 onwards |
| `PPFAS` | PPFAS (Parag Parikh) | 7 schemes | 2022 onwards |
| `QUANT` | quant | 35 schemes | 2022 onwards |
| `SBI` | SBI | 117 schemes | January 2023 onwards |
| `UTI` | UTI | 89 schemes | 2022 onwards |

Every month in that range was found on the site, and up to six of them were read to check. Mirae Asset has a file for each
scheme, so a month takes about two minutes; the others take seconds.

**Manual download**, then `read_file`: `ABSL` Aditya Birla Sun Life, `AXIS` Axis, `HDFC` HDFC, `ICICI` ICICI Prudential,
`KOTAK` Kotak, `NIPPON` Nippon India, `TATA` Tata. Reading is checked on real HDFC and Nippon files; the other five are
not checked yet.

### Errors

Every error is a `MflibError` and says which fund house, what went wrong and what to do next.

| Error | Meaning | What to do |
|---|---|---|
| `InvalidInputError`, `UnknownFundHouseError` | The call is wrong | Fix the call |
| `ManualDownloadError` | The site refuses automated requests | Download by hand, then `read_file` |
| `PortfolioNotFoundError` | Not published for that month | Try later, or another month |
| `NetworkError` | A passing fault that lasted through 3 attempts | Try later |
| `AccessDeniedError` | The site refused this request | Download by hand; do not retry |
| `SourceChangedError` | The site changed | Report it: mflib needs an update |
| `ParseError` | The file is not a readable portfolio | Check it is the monthly portfolio |

`NetworkError` and `AccessDeniedError` are both `FetchError`.

## Good to know

- Changes come from comparing month-ends, so "new" means held now and not then. A merger or demerger can look like that too.
- These are month-end snapshots. Trades reversed within a month, and exact dates and prices, are not in them.
- `mflib` says who it is, waits a second between requests to a site, and does not work around captchas or blocks.
- The data belongs to the fund houses. Check their terms of use before you republish it.
- Not affiliated with AMFI, SEBI or any fund house. Not investment advice.

## Author

Built by Abhishake Gupta. Questions, ideas and feedback are welcome on
[LinkedIn](https://www.linkedin.com/in/abhishake-gupta/) or as a
[GitHub issue](https://github.com/abhishakegupta91/mflib/issues).

## More

[Usage](https://github.com/abhishakegupta91/mflib/blob/main/docs/USAGE.md) · [Design](https://github.com/abhishakegupta91/mflib/blob/main/docs/design.md) · [Contributing](https://github.com/abhishakegupta91/mflib/blob/main/CONTRIBUTING.md) · [Changelog](https://github.com/abhishakegupta91/mflib/blob/main/CHANGELOG.md) · [MIT licence](https://github.com/abhishakegupta91/mflib/blob/main/LICENSE)
