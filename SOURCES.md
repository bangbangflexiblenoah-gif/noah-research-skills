# Provenance

Yinuo Huang, 2026. The Python checks, CLI, examples, tests, explanations and release tooling were written for this project with AI assistance. These distributions contain original work under MIT. They include no upstream source, patches, prompts, datasets or artwork. The following projects informed design or review. Licences refer to the supplied snapshots. No licence is inferred where a repository lacked a clear root licence.

- [nimabahrami/pypsa-skills-kit](https://github.com/nimabahrami/pypsa-skills-kit/tree/aa789fadfb2ad521c3e56be2cf37a6a00a6cc229) at `aa789fadfb2ad521c3e56be2cf37a6a00a6cc229` (MIT). Physical checks and time-accounting boundaries.
- [leoyong1983-spec/AI-PyPSA-Skill](https://github.com/leoyong1983-spec/AI-PyPSA-Skill/tree/1d65e35ef958659d25639ddf91cdf5a97157e4f7) at `1d65e35ef958659d25639ddf91cdf5a97157e4f7` (AGPL-3.0-only). Motivation for checking hour order separately from annual length.
- [anthropics/skills](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070) at `719bc4d770751e89b8937629f83a2f87bcdef070` (Apache-2.0 (skill-creator)). Examples of test prompts and negative routing cases.
- [RufusMacintosh/ai-evidence-skills](https://github.com/RufusMacintosh/ai-evidence-skills/tree/ef973db1e001a6854fe9b64df4cd7e545b7cedf0) at `ef973db1e001a6854fe9b64df4cd7e545b7cedf0` (root licence unconfirmed). Distinction between excerpt matching and factual support.
- [Phreee/meter-anomaly-detection-skill](https://github.com/Phreee/meter-anomaly-detection-skill/tree/cecbd3692f0955174ef05aee11a12393196d65c8) at `cecbd3692f0955174ef05aee11a12393196d65c8` (root licence unconfirmed). Questions about identity preservation and daily completeness.
- [Louismao8888/Academic-Citation-Skill](https://github.com/Louismao8888/Academic-Citation-Skill/tree/06731e16333163ffe244b5c47eee4009fea3823f) at `06731e16333163ffe244b5c47eee4009fea3823f` (Apache-2.0). Separating bibliographic fields from the claim they accompany.
- [mingruiy270-debug/zotero-word-citations-skill](https://github.com/mingruiy270-debug/zotero-word-citations-skill/tree/8738033e967188e4456863c1621a67ee023be9fa) at `8738033e967188e4456863c1621a67ee023be9fa` (MIT). When document editing belongs in a different workflow.
- [AuroraEnergyResearch/eos-mcp-resources](https://github.com/AuroraEnergyResearch/eos-mcp-resources/tree/432bcfc8a56a77db27ea2339ec34f084a83f3b2c) at `432bcfc8a56a77db27ea2339ec34f084a83f3b2c` (root licence unconfirmed). Distribution of independent specialist skills.
- [axisting/axistia-flutter-skills](https://github.com/axisting/axistia-flutter-skills/tree/78874d666feebd8f34260e13652af7fabd93b290) at `78874d666feebd8f34260e13652af7fabd93b290` (MIT). Separation of domain errors from user-facing guidance.

## Technical context

- [PyPSA StorageUnit documentation](https://docs.pypsa.org/latest/user-guide/components/storage-units/) for the model mapping.
- [Elexon settlement periods](https://www.elexon.co.uk/bsc/settlement/) for local day lengths.
- [Crossref on DOI matching limitations](https://www.crossref.org/blog/dois-and-matching-regular-expressions/) for identifier screening.

## Independent implementation

The dispatch tool reads a small CSV contract without a modelling dependency. The meter tool constructs UTC grids from civil dates and traces conflicts to individual rows. The evidence tool keeps the submitted records and separates syntax, literal matching and human judgement. Each folder carries its own copy of the local reporting code. Example inputs are synthetic. No upstream contribution, acceptance, review or endorsement is implied.

## Six additional audits

The six new folders include their own reproducible fixtures, validation rules, tests, method references and a common JSON report contract. Each provenance note lists the scientific sources, the software snapshots that helped frame the questions and the independent work in this package.

- [Storage Economics Auditor](skills/storage-economics-auditor/SOURCES.md)
- [Forecast Uncertainty Auditor](skills/forecast-uncertainty-auditor/SOURCES.md)
- [Scientific Units Auditor](skills/scientific-units-auditor/SOURCES.md)
- [Battery Parameter Auditor](skills/battery-parameter-auditor/SOURCES.md)
- [Econometrics Result Checker](skills/econometrics-result-checker/SOURCES.md)
- [Carbon Inventory Auditor](skills/carbon-inventory-auditor/SOURCES.md)

See the [Agent Skills specification](https://agentskills.io/specification) for the portable folder format. NumPy and SciPy are installed separately for circuit and regression calculations. No third-party source snapshots, patches or scientific datasets form part of these packages.
