# Design

```
get_portfolios("SBI", "2026-11")            read_file("any.xlsx")
        │                                          │
   Amc.find_files      which files? (per AMC)      │
        │                                          │
   HttpClient.get      download (shared)           │
        └──────────────► read_bytes ◄──────────────┘
                 workbook → tables → checks
                             │
                 list[Portfolio] → to_frame
```

| Module | Job |
|---|---|
| `api.py`, `files.py` | The two calls users make |
| `compare.py` | What changed between two dates. Knows nothing about websites |
| `amcs/base.py` | `Amc`: what every fund house shares. `Month`: a checked month |
| `amcs/<name>.py` | One fund house: only how to find a month's files |
| `amcs/_listing.py` | Reading lists of files: links, months in labels, JSON fields |
| `amcs/manual.py` | Fund houses that need a manual download |
| `_http.py` | The only place that talks to a website |
| `_workbook.py` | Opens .xlsx, .xls and ZIP by content, never by extension |
| `_reader.py`, `_cells.py` | Sheets to portfolios; single cells |
| `models.py`, `exceptions.py` | What comes out, and what can go wrong |

A name starting with `_` is private and may change at any time.

## Decisions

- **One reader for all fund houses.** Layouts differ in column order and wording, so the header row is found by its words.
  A fund house gets its own reading code only if that fails.
- **Never guess.** A cell with digits that is not a number is an error. Doubts that do not stop reading go to `warnings`.
- **Percent is worked out, not assumed.** Some files hold 4.39 and others 0.0439 for 4.39%. Market value divided by net
  assets settles which.
- **Schemes are never merged by accident.** Only a table with no title at all continues the one above it. One with a date but no
  recognisable name is an error.
- **A missing month and a changed site are different errors.** Otherwise a broken fund house looks like an empty one.
- **No database and no cache.** Applications decide where data is kept.
- **Quantities are as published.** Splits and bonuses need another data source, so the caller gives the factors. `compare` marks
  likely ones "unclear" instead of reporting a trade that did not happen.
