# Using a BantayDNS snapshot

Choose a dataset and matching format on the [downloads page](https://jervilangelo.github.io/bantaydns/#downloads), or choose a specific tag from [dataset releases](https://github.com/jervilangelo/bantaydns/releases). The archive contains UTF-8 TXT, CSV, JSON, JSONL, Hosts and AdGuard DNS files, plus the manifest, attribution and dated evidence. Revisions from `dataset-2026.12.02.3` also include native resolver formats. Use the category that matches your policy.

## Matching and file formats

| File | Interpretation |
| --- | --- |
| `domains/*.txt`, `json/{adult,gambling,combined}.json` | Sorted unique hostnames. Match exact hostnames by default. |
| `csv/*.csv`, `json/metadata.json`, `jsonl/metadata.jsonl` | Record match scope and classification. JSON metadata includes evidence. |
| `hosts/*.txt` | IPv4 hosts mappings for explicit hostnames. This cannot express a subtree or guaranteed IPv6 behavior. |
| `adblock/*.txt` | AdGuard DNS filter syntax. An anchored hostname regex blocks an exact hostname. A double-pipe rule blocks the explicitly approved subtree. |
| `rpz/*.zone` | BIND response policy zone data. Load as a local primary zone and opt in to it with `response-policy`. Use `bantaydns.rpz` as the zone name and replace the zone serial when updating an existing deployment. |
| `dnsmasq/*.conf` | Include with `conf-file`. Exact rules provide A and AAAA sinkhole answers, and `address` covers approved subtrees. |
| `unbound/*.conf` | Include at the top level. Exact hosts use transparent zones with A and AAAA sinkhole answers. Approved subtrees return NXDOMAIN. |

Resolver-specific files are alternatives. Choose one category file for a deployment. Check precedence against existing policies before applying an update.

Confirm your consumer’s hostname matching behavior before enabling a new format. Some clients treat bare names as subtrees. The AdGuard DNS file targets DNS filtering syntax. Browser extensions have separate syntax. [AdGuard DNS syntax reference](https://adguard-dns.io/kb/general/dns-filtering-syntax/)

## Local use

After validating the download, save the chosen list locally. Normalize application hostnames to lowercase ASCII IDNA and strip a final dot before matching.

```js
import { readFile } from "node:fs/promises";
const names = new Set(JSON.parse(await readFile("json/combined.json", "utf8")));
const hostname = new URL(process.argv[2]).hostname.replace(/\.$/, "");
console.log(names.has(hostname));
```

```python
import json
from pathlib import Path
from src.normalize import normalize_domain

names = set(json.loads(Path("json/combined.json").read_text(encoding="utf-8")))
print(normalize_domain("https://sub.example.com/path") in names)
```

## Integrity, cache and rollback

Download the archive and `archive.sha256` from the same trusted pinned release. Check the archive hash before extraction, then run `sha256sum -c SHA256SUMS` in the extracted directory or verify each entry with your platform’s SHA-256 utility. The manifest provides per-file sizes, hashes, unique-hostname counts and source attributions. Keep the prior verified snapshot and switch your active file only after all checks pass. If a release causes a regression, restore the prior snapshot and report the issue with both version tags. Check for new releases periodically and cache locally between checks.

Dataset tags use `dataset-YYYY.MM.DD.N`, with `N` increasing for further releases that day. Released tags and assets stay immutable. Canonical CSVs can also be inspected at the same tag on GitHub Raw. Always pin a release for applications.

The original unprefixed download names still refer to Philippine-verified coverage. New files are prefixed with the dataset group. Scoped formats carry supported subtree rules; exact-only TXT, JSON and Hosts downloads omit subtree-only records and may be unavailable for a subtree-only dataset. `website.json` lists pinned and latest-release URLs, file sizes, counts and integrity hashes.
