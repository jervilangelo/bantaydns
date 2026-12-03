<p align="center">
  <a href="https://jervilangelo.github.io/bantaydns/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/branding/bantaydns-logo-dark.svg">
      <img src="assets/branding/bantaydns-logo.svg" alt="BantayDNS" width="360">
    </picture>
  </a>
</p>

<h1 align="center">BantayDNS</h1>

**An open-source DNS blocklist tailored to the Filipino digital landscape.**

BantayDNS aims to identify pornography, online gambling, and other website content contrary to biblical standards of morality. It provides a foundation for domain data that developers, researchers, network administrators, and filtering projects can use in their own tools.

<p align="center">
  <a href="https://github.com/jervilangelo/bantaydns/actions/workflows/validate.yml"><img alt="Repository validation" src="https://github.com/jervilangelo/bantaydns/actions/workflows/validate.yml/badge.svg?branch=main"></a>
  <br>
  <a href="LICENSE">MIT software</a> ·
  <a href="LICENSE-DATA">CC0 original data</a> ·
  <a href="https://github.com/jervilangelo/bantaydns/releases">Free dataset downloads</a>
</p>

<p align="center">
  <a href="https://jervilangelo.github.io/bantaydns/">Website</a> ·
  <a href="#download-dataset">Download Dataset</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="#contributing">Contribute</a>
</p>

## About BantayDNS

BantayDNS was created to give people freely accessible filtering data and help communities build tools for healthier, more responsible internet use. Christian convictions guide the project’s purpose. Anyone can use the data, including projects outside the Philippines, subject to the applicable licenses.

- **Developers and filtering projects** can integrate the lists into applications, browser extensions, security tools, and existing filters.
- **Researchers** can use the classifications and source references to study coverage, provenance, and overlap with other lists.
- **Network administrators** can choose an output for their DNS or network filtering tool.
- **Individuals and communities** can use the lists with a compatible filter to set boundaries online.

## Dataset coverage

| Collection | What it contains |
| --- | --- |
| **Philippine Adult, Gambling, and Combined** | Independently reviewed hostnames with documented Philippine origin, targeting, or prevalence. |
| **Global Adult and Gambling** | Maintainer-supplied entries and eligible upstream sources. Global Combined joins the two categories. |
| **Expanded Combined** | The deduplicated union of Philippine, maintainer-supplied, and eligible international adult and gambling entries. |
| **Global NSFW** | A separate HaGeZi collection with upstream classification and GPL-3.0 terms. |

BantayDNS normalizes and deduplicates hostnames, records source attribution, and checks matching scope and protected names. Verified Philippine records include dated evidence. PAGCOR authorization is recorded where supported and does not exempt a gambling hostname from inclusion. [Source inventory and evidence policy](SOURCES.md)

## Download Dataset

Start with **Expanded Combined** for wider adult and gambling coverage, or **Philippine Combined** for independently verified local coverage. The website shows the current dataset counts, matching scope, and download sizes. [Download selector](https://jervilangelo.github.io/bantaydns/#downloads) · [Versioned releases](https://github.com/jervilangelo/bantaydns/releases)

| Dataset | TXT | JSON | CSV |
| --- | --- | --- | --- |
| Expanded Combined | [Download](https://github.com/jervilangelo/bantaydns/releases/latest/download/expanded-combined.txt) | [Download](https://github.com/jervilangelo/bantaydns/releases/latest/download/expanded-combined.json) | [Download](https://github.com/jervilangelo/bantaydns/releases/latest/download/expanded-combined.csv) |
| Philippine Combined | [Download](https://github.com/jervilangelo/bantaydns/releases/latest/download/philippine-combined.txt) | [Download](https://github.com/jervilangelo/bantaydns/releases/latest/download/philippine-combined.json) | [Download](https://github.com/jervilangelo/bantaydns/releases/latest/download/philippine-combined.csv) |

| Format | Use |
| --- | --- |
| TXT and JSON | Flat lists for exact-host matching. Subtree-only entries are omitted. |
| CSV and JSONL | Structured records with source IDs and matching scope. |
| Hosts | Explicit IPv4 sinkhole mappings for individual hostnames. |
| AdGuard DNS | DNS filtering rules that encode exact-host or subtree scope. |
| BIND RPZ, dnsmasq, and Unbound | Resolver-specific files for compatible deployments. |

BantayDNS supplies filtering data. To enable filtering, configure a compatible tool or use the data in your own implementation. Check how your tool handles subdomains before importing. [Matching, checksums, and rollback](docs/CONSUMPTION.md)

### Try an exact-host lookup

This Python example reads a pinned public Philippine dataset. Change the hostname to test your own input. Applications should cache the downloaded file and verify its checksum before replacing a known-good copy.

~~~python
import json
from urllib.parse import urlsplit
from urllib.request import urlopen

url = (
    "https://github.com/jervilangelo/bantaydns/releases/download/"
    "dataset-2026.12.02.6/philippine-combined.json"
)
with urlopen(url, timeout=15) as response:
    blocked = set(json.load(response))

hostname = urlsplit("https://sub.example.com/path").hostname
canonical = hostname.rstrip(".").encode("idna").decode("ascii").lower()
print(canonical in blocked)
~~~

## Documentation

- [Consumer guide](docs/CONSUMPTION.md) covers formats, integrity checks, and rollback.
- [Source inventory](SOURCES.md) covers evidence, attribution, and redistribution.
- [Contributing guide](CONTRIBUTING.md) covers review and local development.

<details>
<summary>Local setup and validation</summary>

Use Python 3.12 from the repository root. Activate the virtual environment with <code>source .venv/bin/activate</code> on macOS or Linux, or <code>.\.venv\Scripts\Activate.ps1</code> in PowerShell.

~~~bash
python -m venv .venv
# Activate the environment before running the remaining commands.
python -m pip install -r requirements-dev.txt
python main.py normalize "https://Sub.Example.COM/path"
python main.py validate
python -m pytest -q
python main.py build dataset-2000.01.01.1
~~~

The build writes the Philippine-verified distribution under <code>dist/</code>. The example tag is for a local test build. Canonical records and their evidence live in <code>data/verified/</code>, nominations and working records in <code>data/maintainer/</code> and <code>data/pending/</code>, and validation contracts in <code>config/</code> and <code>schemas/</code>.

</details>

## Contributing

Suggestions, corrections, integration improvements, and bug reports are welcome. For dataset changes, include the exact hostname and dated public evidence. Keep explicit material, credentials, and private browsing history out of public issues.

[Suggest a hostname](https://github.com/jervilangelo/bantaydns/issues/new?template=domain-submission.yml) · [Report a false positive](https://github.com/jervilangelo/bantaydns/issues/new?template=false-positive.yml) · [Suggest a source or report a bug](https://github.com/jervilangelo/bantaydns/issues/new/choose) · [Contribution guide](CONTRIBUTING.md)

If you find the dataset useful, consider [starring BantayDNS on GitHub](https://github.com/jervilangelo/bantaydns).

## Licensing

| Material | Applicable terms |
| --- | --- |
| Original software | [MIT License](LICENSE) |
| Original dataset contributions | [CC0 1.0 Universal](LICENSE-DATA), to the extent contributors hold the necessary rights |
| Third-party data and materials | The respective upstream terms and attribution notices in [SOURCES.md](SOURCES.md) and the release |
| Branding assets | Outside the software and dataset license grants. See the [branding guide](assets/branding/README.md). |

## About the Developer

**BantayDNS was developed by Jervil Angelo De Leon.** It’s an independent open-source initiative to make useful filtering data freely accessible to developers and the wider community. You’re welcome to explore my other projects and connect with me.

[Portfolio](https://jervilangelo.online/) · [GitHub](https://github.com/jervilangelo) · [LinkedIn](https://www.linkedin.com/in/jervilangelo/)

**Soli Deo Gloria!**
