# Changelog

Format: [Keep a Changelog](https://keepachangelog.com). Versions: [semantic versioning](https://semver.org).

## Unreleased

## 0.2.0 - 2026-12-24

Seven more fund houses download automatically, eight in all, with about 580 schemes for November 2026. Months back to 2022
(2023 for SBI) now work too.

### Added

- DSP, Franklin Templeton, Mirae Asset, Motilal Oswal, PPFAS, quant and UTI in `get_portfolios`.

### Fixed

- SBI: months titled "All Scheme Monthly Portfolio", such as September 2025, were reported as a changed site.
- Two schemes in one sheet can no longer be merged when the second name is not recognised; it is now an error.
- Scheme names without a word like "Fund", such as "Franklin India TAXSHIELD", are recognised.
- Hidden files that a Mac adds to a ZIP are skipped.
- A binary .xlsb file gets a message saying what to do.

## 0.1.0 - 2026-12-24

The first release: SBI downloads automatically, and any monthly portfolio file can be read into one table.

### Added

- `get_portfolios` downloads a fund house's month-end portfolios. SBI is the first.
- `read_file` reads a downloaded .xls, .xlsx or ZIP; checked on real files from ten fund houses.
- `to_frame` turns portfolios into one pandas table.
- `list_amcs` and `get_amc` name the fund houses, including seven that need a manual download.
- Passing network faults are retried, honouring `Retry-After`; refusals never are.
- Usage guide for each fund house.
- Errors derived from `MflibError`, each saying what to do next.
