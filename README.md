<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/bantaydns-logo-dark.svg">
    <img src="assets/branding/bantaydns-logo.svg" alt="BantayDNS" width="360">
  </picture>
</p>

# BantayDNS

**An open-source DNS blocklist tailored to the Philippine digital landscape.**

BantayDNS aims to identify pornography, online gambling, and other website content contrary to biblical standards of morality. It provides a foundation for domain data that developers, researchers, network administrators, and filtering projects can use in their own tools.

## Scope

| Category | Coverage |
| --- | --- |
| Adult | Dedicated pornography sites, explicit streaming and subscriptions, forums, distributors, and affiliates |
| Gambling | Licensed and unlicensed online casinos, sports betting, e-sabong, bingo, poker, slots, lottery betting, cryptocurrency gambling, and dedicated affiliates and mirrors |

PAGCOR authorization is recorded as metadata. Licensed gambling remains in scope. Government and regulatory sites, legitimate education and health resources, addiction recovery services, banking and payments, and shared or general-purpose infrastructure are protected from blanket blocking.

Philippine relevance requires evidence of local origin or operation, intentional targeting of Filipino audiences, or significant use among Filipino audiences. A `.ph` suffix or local accessibility alone cannot establish relevance.

## Development status

The public dataset contains **1 adult hostname and 2 gambling hostnames**, supported by eight evidence records. This is initial coverage. [Download a versioned dataset](https://github.com/jervilangelo/bantaydns/releases) The CLI normalizes hostnames and validates configuration, schemas, and datasets offline. The repository contains the reviewed CSVs and evidence. Scheduled collection produces aggregate summaries, and maintainers review candidates before releasing dataset changes.

| Directory | Purpose |
| --- | --- |
| `config/` | Classification vocabulary and exclusions, source registry, allowlist, and hybrid discovery settings |
| `schemas/` | JSON Schemas for domain, candidate, evidence, configuration and the planned release manifest |
| `data/pending/` and `data/verified/` | Separate candidate and reviewed domain records, each with its own evidence table |
| `src/` and `tests/` | Normalization, deduplication, local validation and offline tests |

CSV array cells use JSON arrays and nullable cells use empty text. The record key is `(domain, category)`. The `source_ids` field points to evidence IDs. Each evidence row has a source ID, a public locator, a dated claim, and a redistribution status. Verified records require evidence for classification and for each Philippine relevance type claimed. DNS status records a separate observation. Match scope is explicit. Subtree scope requires additional review evidence. Unknown sources default to manual review and automatic publication is disabled.

## Local setup

With Python 3.12, run from the repository root.

```bash
python -m venv .venv
# macOS and Linux
source .venv/bin/activate
# Windows PowerShell instead
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py --help
python main.py normalize "HTTPS://Sub.Example.COM/path?from=docs#example"
python main.py validate
python main.py collect pagcor-gsa > pagcor-gsa.json
python main.py review pagcor-gsa.json
python main.py build dataset-2026.12.02.3
```

The normalization example returns `sub.example.com`. The collect command fetches an official PAGCOR source. The review command combines local batches and reports candidate decisions. The build command creates a versioned local preview with plain hostname lists, structured data, resolver formats, attribution, and SHA-256 checksums under `dist/`. Consume the hostname arrays and TXT lists using exact matches, or consult metadata for explicit match scope. Rebuilding the same version produces identical files. Use a new revision when inputs change. Invalid hostnames or repository data produce an error and a nonzero exit code.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Roadmap and documentation

Branding (Phase 0), project initialization (Phase 1), source research (Phase 2), data engineering (Phase 3), initial verified datasets (Phase 4), developer distribution (Phase 5), automation (Phase 6), public release (Phase 7), and community expansion (Phase 8).

- [Download, matching scope and rollback](docs/CONSUMPTION.md)
- [Contribution guide](CONTRIBUTING.md)
- [Brand assets and usage](assets/branding/README.md)
- [Source inventory and evidence policy](SOURCES.md)
- [Master technical blueprint](docs/MASTER_BLUEPRINT.md)
- [Development phases and completion criteria](docs/DEVELOPMENT_PHASES.md)

## Contributing

Use the issue forms to propose hostnames or sources, report corrections, or flag tooling problems. Provide public evidence and keep explicit media, personal browsing data and credentials out of submissions. [Issue forms](https://github.com/jervilangelo/bantaydns/issues/new/choose)

## Licensing

Original software is available under the [MIT License](LICENSE). Original dataset contributions are dedicated under [CC0 1.0 Universal](LICENSE-DATA) to the extent contributors hold the necessary rights. Third-party material remains subject to its own terms. Branding assets are outside these grants.
