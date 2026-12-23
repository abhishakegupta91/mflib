# Usage

- [Common to every fund house](#common-to-every-fund-house)
- [What changed](#what-changed)
- Automatic: [DSP](#dsp) · [FRANKLIN](#franklin) · [MIRAE](#mirae) · [MOTILAL](#motilal) · [PPFAS](#ppfas) · [QUANT](#quant) · [SBI](#sbi) · [UTI](#uti)
- Manual download: [ABSL](#absl) · [AXIS](#axis) · [HDFC](#hdfc) · [ICICI](#icici) · [KOTAK](#kotak) · [NIPPON](#nippon) · [TATA](#tata)
- [Files from other fund houses](#files-from-other-fund-houses)

Checked in December 2026. Sites change; `SourceChangedError` means one did.

## Common to every fund house

Both calls return a list of `Portfolio`, one per scheme, and `to_frame` gives the same columns and types for all of them.

```python
import mflib

portfolios = mflib.get_portfolios("SBI", "2026-11")  # download
portfolios = mflib.read_file("downloaded.xlsx")  # or read a file you have
table = mflib.to_frame(portfolios)
```

**One stock across the schemes.** Leave derivatives out, and write `table["isin"]`: `table.isin` is a pandas method.

```python
shares = table[(table["isin"] == "INE040A01034") & ~table["is_derivative"]]
shares[["scheme", "quantity", "weight_pct"]].sort_values("weight_pct", ascending=False)
```

**One scheme.**

```python
bluechip = next(p for p in portfolios if "Large Cap" in p.scheme)
bluechip.as_of, bluechip.net_assets_lakh, bluechip.warnings
bluechip.to_frame()
```

**Which fund houses download automatically.**

```python
[(amc.code, amc.automatic, amc.page) for amc in mflib.list_amcs()]
```

**Handling failure.** Passing faults are already retried, three attempts in all. A call returns every scheme or raises:
never part of the data.

```python
try:
    portfolios = mflib.get_portfolios("SBI", "2026-11")
except mflib.PortfolioNotFoundError:
    ...  # not published for that month
except mflib.NetworkError:
    ...  # still failing after the retries: try later
except (mflib.ManualDownloadError, mflib.AccessDeniedError) as error:
    print(error)  # download by hand, then read_file
```

**Your own timeout, attempts or proxy session.**

```python
http = mflib.HttpClient(timeout=120, attempts=5, pause=2)
mflib.get_portfolios("SBI", "2026-11", http=http)
```

### What is the same, and what is not

| Same for every fund house | As each fund house prints it |
|---|---|
| Columns, their order and types | Spelling of scheme and security names |
| `weight_pct` in percent, market value in ₹ lakh | Wording of `industry` and `section` |
| Number of shares in `quantity` | `quantity` of **debt**: some count securities, others print rupees of face value |

So match securities by ISIN, not by name, and compare debt by market value, not quantity.

## What changed

`get_changes` downloads two month-ends and compares them. `compare` does the same with portfolios you already have, from
`get_portfolios` or `read_file`, so it also works for the manual fund houses.

```python
changes = mflib.get_changes("SBI", "2026-11", months=6)

before = mflib.get_portfolios("SBI", "2026-05")
after = mflib.get_portfolios("SBI", "2026-11")
changes = mflib.compare(before, after)
```

`changes.table` has a row for each scheme and security: `scheme`, `isin`, `name`, `action`, `quantity_before`, `quantity_after`,
`quantity_change`, `quantity_change_pct`, `weight_before`, `weight_after`, `value_before_lakh`, `value_after_lakh`.

| `action` | Meaning |
|---|---|
| `new`, `exited` | Held on one date only |
| `increased`, `reduced`, `unchanged` | By number of shares |
| `unclear` | A split or bonus looks likely, or a quantity is missing. `quantity_change` is empty |

**The stocks most schemes bought.**

```python
bought = changes.table[changes.table["action"].isin(["new", "increased"])]
bought.groupby(["isin", "name"]).size().sort_values(ascending=False).head(10)
```

**Splits and bonuses.** They change the number of shares without a trade. `mflib` has no list of them, so it marks likely ones
as unclear and names them in `needs_factor`. Give the shares held after for each share before, and compare again:

```python
changes.needs_factor  # ("INE342J01019", ...)
changes = mflib.compare(before, after, factors={"INE342J01019": 6})  # a 5:1 bonus: 1 share became 6
```

Use 5 for a ₹10 share split into ₹2, 2 for a 1:1 bonus, and 1 if the price simply fell. A share that got a new ISIN in the
split is still one row, and either ISIN works. Small bonuses can go unnoticed when every scheme also traded the share, so check a
surprising increase.

**Renamed schemes.** Names are matched through small spelling differences and notes such as "(Formerly known as ...)". The
rest are listed, and you can say which belong together:

```python
changes.only_before, changes.only_after
changes = mflib.compare(
    before, after, renamed={"UTI Low Duration Fund": "UTI Ultra Short to Short Term Fund"}
)
```

**What is compared.** Shares, REIT and InvIT units, fund units and foreign shares. Debt is left out because it matures, and
derivatives because they are not holdings. An arbitrage fund's shares are hedged with futures, so its purchases are not a
view on the stock.

## DSP

DSP Mutual Fund · automatic · [page](https://www.dspim.com/mandatory-disclosures/portfolio-disclosures)

```python
portfolios = mflib.get_portfolios("DSP", "2026-11")
```

A ZIP with an equity and a debt workbook. November 2026: 92 schemes, 4,469 holdings.

## FRANKLIN

Franklin Templeton Mutual Fund · automatic · [page](https://www.franklintempletonindia.com/reports)

```python
portfolios = mflib.get_portfolios("FRANKLIN", "2026-11")
```

One workbook with every scheme. November 2026: 41 schemes, 1,646 holdings. Portfolios are often dated the last working day, so
`as_of` for May 2026 is the 29th. Two old segregated Yes Bank portfolios carry a weight warning, because their value is zero.

## MIRAE

Mirae Asset Mutual Fund · automatic · [page](https://www.miraeassetmf.co.in/downloads/portfolio)

```python
portfolios = mflib.get_portfolios("MIRAE", "2026-11")
```

One workbook per scheme, so a month takes about two minutes: 101 files for November 2026 (5,840 holdings), a second apart.
Save the result if you need it again.

## MOTILAL

Motilal Oswal Mutual Fund · automatic · [page](https://www.motilaloswalmf.com/downloads/scheme-portfolio-details)

```python
portfolios = mflib.get_portfolios("MOTILAL", "2026-11")
```

One workbook with every scheme. November 2026: 97 schemes, 6,471 holdings.

## PPFAS

PPFAS Mutual Fund · automatic · [page](https://amc.ppfas.com/downloads/portfolio-disclosure/)

```python
portfolios = mflib.get_portfolios("PPFAS", "2026-11")
```

One consolidated workbook. November 2026: 7 schemes, 518 holdings. Foreign shares are included, with their own ISINs.

## QUANT

quant Mutual Fund · automatic · [page](https://quantmutual.com/statutory-disclosures)

```python
portfolios = mflib.get_portfolios("QUANT", "2026-11")
```

One workbook with every scheme. November 2026: 35 schemes, 1,422 holdings. Futures carry the share's ISIN, so use `is_derivative`.
Every scheme warns about `INCBLO...`: a placeholder for overnight repo, not a wrong share.

## SBI

SBI Mutual Fund · automatic · [page](https://www.sbimf.com/portfolios)

```python
portfolios = mflib.get_portfolios("SBI", "2026-11")
```

One workbook with every scheme. November 2026: 117 schemes, 5,745 holdings. Months from January 2023 work. Older
files are in the binary .xlsb format: open them in Excel, save as .xlsx and use `read_file`.

## UTI

UTI Mutual Fund · automatic · [page](https://www.utimf.com/downloads/consolidate-all-portfolio-disclosure)

```python
portfolios = mflib.get_portfolios("UTI", "2026-11")
```

A ZIP whose exposure workbook has every scheme. November 2026: 89 schemes, 5,779 holdings. Futures carry the share's ISIN, so use
`is_derivative`. The `quantity` of government bonds and money-market papers is rupees of face value.

## ABSL

Aditya Birla Sun Life Mutual Fund · manual · [page](https://mutualfund.adityabirlacapital.com/forms-and-downloads/portfolio)

Open "Monthly Portfolio" on the page, download the month, then:

```python
portfolios = mflib.read_file("absl-november-2026.xlsx")
```

Not yet checked on a real file.

## AXIS

Axis Mutual Fund · manual · [page](https://www.axismf.com/statutory-disclosures)

Open "Portfolios" on the page, download the month, then:

```python
portfolios = mflib.read_file("axis-november-2026.xlsx")
```

Not yet checked on a real file.

## HDFC

HDFC Mutual Fund · manual · [page](https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio)

One workbook per scheme: 111 files for November 2026. Save the ones you want in a folder and read them together:

```python
from pathlib import Path

portfolios = [p for file in sorted(Path("hdfc").glob("*.xls*")) for p in mflib.read_file(file)]
```

Checked on HDFC Mid Cap Fund, November 2026.

## ICICI

ICICI Prudential Mutual Fund · manual · [page](https://www.icicipruamc.com/)

Look for the monthly portfolio among the site's downloads (the link on AMFI's list is dead), then:

```python
portfolios = mflib.read_file("icici-november-2026.zip")
```

Not yet checked on a real file.

## KOTAK

Kotak Mahindra Mutual Fund · manual · [page](https://www.kotakmf.com/Information/forms-and-downloads)

The page asks for a captcha. Download the monthly portfolio, then:

```python
portfolios = mflib.read_file("kotak-november-2026.xlsx")
```

Not yet checked on a real file.

## NIPPON

Nippon India Mutual Fund · manual · [page](https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures)

One workbook with every scheme:

```python
portfolios = mflib.read_file("NIMF-MONTHLY-PORTFOLIO-30-Nov-26.xls")
```

Checked on November 2026: 108 schemes. Five carry the warning "A second table dated 2020-03-06 was left out": those are old
segregated Yes Bank bonds, not part of the month's portfolio.

## TATA

Tata Mutual Fund · manual · [page](https://www.tatamutualfund.com/schemes-related)

Download the monthly portfolio, then:

```python
portfolios = mflib.read_file("tata-november-2026.xlsx")
```

Not yet checked on a real file.

## Files from other fund houses

Try `read_file` on any monthly portfolio. It needs a table with columns for name, ISIN, quantity, market value and percent of
net assets, in any order. If it fails on one, please open an issue with the fund house, the month and the error message.
