# Contributing

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
./check.sh                      # format, lint, types, tests: what CI runs
.venv/bin/pytest -m live        # against the real sites; run it when you touch a fund house
```

## Adding a fund house

1. Open its portfolio page and find how it lists files. If a plain request is refused or meets a captcha, add it to
   `amcs/manual.py` and stop there: `mflib` does not work around blocks.
2. Add `src/mflib/amcs/<name>.py` with a subclass of `Amc`: `code`, `name`, `page` and `find_files`. `sbi.py` is an example.
   - Return `[]` when the site works but has nothing for the month.
   - Raise `SourceChangedError` when the answer is not what you expect.
3. Add it to `_ALL` in `amcs/__init__.py`.
4. Add the site's list, cut down, to `tests/listings.py`, with files that must not be picked; the shared tests do the rest.
   Never commit a fund house's real file.
5. Run the live test, add a section to `docs/USAGE.md` (a test checks it), update the table in the README, and add a line to `CHANGELOG.md`.

## Style

- Every public class and function has a docstring: what it does, `Args`, `Returns`, `Raises`. Ruff checks this.
- Everything is typed; mypy runs in strict mode.
- An error message says what failed and what to do next.
- One change per commit, titled `feat:`, `fix:`, `docs:`, `test:` or `chore:`.

## Versions

[Semantic versioning](https://semver.org): fixes raise the last number, new features the middle one, and breaking changes
the first. Before 1.0 a breaking change raises the middle number. The version is in `src/mflib/_version.py`, nowhere else.

Every release has a version, a tag and a description. Open its changelog section with a sentence or two on what it brings; that
section becomes the text of the GitHub release, and a test checks it is there.

To release: set the version, move "Unreleased" in the changelog under it with the date, commit and push. Then push the tag:

```bash
git tag vX.Y.Z && git push origin vX.Y.Z
```

The release workflow does the rest: tests, PyPI, GitHub release. A version on PyPI can never be replaced.
