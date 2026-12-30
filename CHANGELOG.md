# Changelog

## 0.2.0 · local candidate

- Add six standalone offline audits for annual storage cash flows, rolling forecast intervals, measurement units, one-RC battery parameters, regression entries and carbon ledgers.
- Ship one passing and one review fixture per new contract, plus English and Chinese instructions, method notes and local regression tests.
- Build all nine ZIPs from explicit file lists. Each carries its own provenance and licence. The original three packages retain their 0.1.0 CLI versions.
- Keep cloud workflows disabled. The distribution can be tested from separate local Python environments.

## 0.1.0

Initial release with three standalone offline CLIs, agent routing instructions, bilingual guides and synthetic test fixtures.

- Check a single electricity bus or a storage schedule on a fixed time grid.
- Audit GB half-hour exports with clock changes and per-meter streaks.
- Inspect JSON evidence snapshots for quote matches, identifier collisions and malformed authorities.
- Generate local JSON and Markdown reports, independent archives and SHA-256 digests.
