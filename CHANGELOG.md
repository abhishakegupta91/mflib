# Changelog

Format: [Keep a Changelog](https://keepachangelog.com). Versions: [semantic versioning](https://semver.org).

## Unreleased

## 0.1.0 - 2026-12-24

### Added

- `get_portfolios` downloads a fund house's month-end portfolios. SBI is the first.
- `read_file` reads a downloaded .xls, .xlsx or ZIP; checked on real files from ten fund houses.
- `to_frame` turns portfolios into one pandas table.
- `list_amcs` and `get_amc` name the fund houses, including seven that need a manual download.
- Passing network faults are retried, honouring `Retry-After`; refusals never are.
- Usage guide for each fund house.
- Errors derived from `MflibError`, each saying what to do next.
