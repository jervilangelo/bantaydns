# BantayDNS — Master Technical Blueprint

**Safer internet for Filipinos. Built on biblical principles. Open to everyone.**

**Public-facing project description:** BantayDNS is a free, open-source DNS blocklist project designed to identify pornography, online gambling, and other websites that promote content contrary to biblical standards of morality, with a particular focus on the Philippine digital landscape. Through planned automated discovery and community-driven verification, BantayDNS aims to identify newly emerging and widely used websites among Filipino audiences and provide regularly updated, reliable datasets that help developers, organizations, families and individuals create safer online environments. Continuous scanning and distribution are roadmap objectives rather than current capabilities.

Status: proposed architecture / pre-release. Repository: https://github.com/jervilangelo/bantaydns. This specification does not claim that its components have been implemented. The [development phases](DEVELOPMENT_PHASES.md) define delivery gates, with no time estimates.

## 1. Purpose and identity

BantayDNS provides a public, independently maintained Philippine-focused domain dataset for developers, researchers, institutions, network administrators and existing filtering projects. Biblical moral convictions guide the initial content categories, but the data is intended for everyone. BantayDNS is a **data provider**, not a DNS resolver, VPN, browser extension, API server or censorship service. Developers choose which datasets to use and how to enforce them. Inclusion means the domain meets a documented content-filtering classification; it does **not** assert illegal activity.

The mission is to collect, validate, maintain and distribute accurate, interoperable domain datasets. The vision is to become a trustworthy upstream source of Philippine-focused data for local and international ecosystems.

Core priorities: Philippine specificity; transparent category definitions; evidence and provenance; false-positive prevention; predictable developer contracts; source-rights compliance; reviewable contributions; zero-cost GitHub-native operations.

## 2. Phase 0: Branding and marketing specifications

Name: **BantayDNS**. Primary descriptor: *An open-source DNS blocklist tailored to the Philippine digital landscape.* Secondary tagline: *Built for the Philippines. Open to the world.*

Proposed branding: shield with DNS nodes, forest green `#173D32`, midnight `#14212B`, ivory `#F5F3EA`, muted gold `#C6A15B`. Favor clean technical typography and designs legible at small sizes. Deliver original SVG master logo, horizontal and stacked variants, monochrome and dark/light versions, favicon, PNG social image, README banner, color/typography guidelines and usage rules. Confirm name and artwork rights before publishing. Do not imply independent validation, official government endorsement or comprehensive national coverage before evidence exists.

Marketing plan must identify developer, researcher, network administrator, family and institutional audiences; establish channels for GitHub developer outreach, launch copy and contribution calls. Use authentic measured coverage statistics rather than aspirational numbers. Store branding assets under `assets/branding/`.

## 3. Content policy and data boundaries

| Dataset | Included | Excluded |
|---|---|---|
| Adult | Dedicated pornography, explicit streaming and subscriptions, pornography forums, AI pornography, dedicated distribution/affiliate sites | Medical, educational, recovery and mixed-purpose legitimate services |
| Gambling | All online gambling: PAGCOR-licensed and unlicensed casinos, sports betting, e-sabong, online bingo/poker/slots/lottery betting, crypto gambling, dedicated promotional sites, affiliates and verified mirrors | Regulators, addiction recovery, neutral reporting and education |
| Combined | Union of independently reviewed category datasets | Domains excluded by quality/allowlist policy |

**PAGCOR licensing never exempts gambling.** Store regulatory status as evidence-backed metadata with an observation date, not a criterion for blocking. If a gambling site is licensed, it remains in scope. Domain classification is independent of legal classification.

Do not automatically block whole general-purpose sites because a subpage contains targeted content; DNS cannot filter URL paths. Do not block parent shared-hosting or CDN zones to reach individual hosted services. New categories require a documented definition, exclusions, tests and a maintainer review.

Out of scope for MVP: Resolve integration, authentication, user tracking, browser extension, dedicated API, cloud servers, databases, website and paid services.

## 4. Architecture and processing flow

```mermaid
flowchart TD
  A[Official and research sources] --> C[Source-specific collectors]
  B[Community proposals] --> R[Pending review]
  C --> N[Normalize / deduplicate]
  N --> V[Evidence and classification validation]
  V --> R
  R --> M[Approved master datasets]
  M --> G[Deterministic format builder]
  G --> D[GitHub Raw and Releases]
  G --> S[Manifest / checksums / statistics]
  D --> U[Developers and filter clients]
```

Python 3.12; GitHub and GitHub Actions; Requests, BeautifulSoup, PyMuPDF, idna, tldextract, dnspython, Pydantic, PyYAML and pytest. Pin actual runtime dependencies and public suffix snapshot. CSV is the proposed canonical store for approved domain records, with a separate evidence CSV. GitHub is the version history and delivery infrastructure. No persistent server/database.

## 5. Repository layout

```text
bantaydns/
├── README.md
├── docs/
│   ├── MASTER_BLUEPRINT.md
│   └── DEVELOPMENT_PHASES.md
├── assets/branding/
├── .github/
│   ├── workflows/{collect,validate,release}.yml
│   └── ISSUE_TEMPLATE/{domain-submission,false-positive,source-suggestion,bug-report}.yml
├── config/{sources,categories,settings}.yml
├── data/
│   ├── raw/             # only redistributable source snapshots
│   ├── pending/candidates.csv
│   └── verified/{adult,gambling,evidence}.csv
├── lists/{custom-adult,custom-gambling,allowlist}.txt
├── src/
│   ├── collectors/{pagcor,ntc,citizenlab,ooni,community}.py
│   └── {normalize,deduplicate,classify,validate,build,statistics,compare}.py
├── schemas/{domain,manifest}.schema.json
├── dist/
│   ├── domains/
│   ├── csv/
│   ├── json/
│   ├── hosts/
│   ├── adblock/
│   ├── jsonl/           # later
│   ├── rpz/             # later
│   ├── dnsmasq/         # later
│   ├── unbound/         # later
│   ├── manifest.json
│   └── SHA256SUMS
├── reports/{statistics,coverage,changes}.json
├── tests/
├── main.py
├── requirements.txt
├── SOURCES.md
├── CONTRIBUTING.md
├── LICENSE
├── LICENSE-DATA
└── .gitignore
```

**`data/verified/` is the source of truth.** All `dist/` files are generated. No manually edited output files. Keep restricted or unneeded raw snapshots out of Git history.

## 6. Candidate source inventory and governance

| Source | Potential purpose |
|---|---|
| [PAGCOR](https://www.pagcor.ph/) | Official licensed online gambling domain discovery |
| [NTC](https://ntc.gov.ph/) | Public domain blocking directives |
| [Citizen Lab Philippine Test List](https://github.com/citizenlab/test-lists/blob/master/lists/ph.csv) | Philippine research domain candidates |
| [OONI Explorer PH](https://explorer.ooni.org/country/PH) | Network measurement context, not content proof |
| [iMAP](https://imap.sinarproject.org/) | Regional internet research |
| Public academic/industry reports | Specific audience and classification evidence |
| GitHub issues/manual reports | Reviewable local discovery candidates |
| [StevenBlack](https://github.com/StevenBlack/hosts), [HaGeZi](https://github.com/hagezi/dns-blocklists), [Block List Project](https://github.com/blocklistproject/Lists), [OISD](https://oisd.nl/), [UT1](https://dsi.ut-capitole.fr/blacklists/) | Reference and overlap comparisons |

All links are **candidate research resources**, not confirmed usable collector APIs or redistribution authorizations. For every enabled source record: `source_id`, publisher, URL, documented license and terms, permitted usage, attribution requirements, format, extractor version, retrieval cadence, last success, reviewed date and checksum. Disable sources whose availability, license or technical contract is not verified. Do not copy third-party bulk lists under CC0 without clearance; rights to source content remain with its owner.

Government designation can establish relevant official context, not measured traffic popularity. International presence alone is not proof of Philippine relevance.

## 7. Domain and evidence data models

Canonical record key is `(domain, category)`; support multiple evidence rows per domain and multiple categories for the same hostname.

| Field | Meaning / allowed values |
|---|---|
| `domain` | Lowercase ASCII IDNA normalized hostname |
| `category` | `adult` or `gambling` |
| `subcategory` | Controlled category-specific vocabulary |
| `country` | `PH` for local relevance |
| `ph_relevance` | `philippine-origin`, `philippine-targeted`, `philippine-prevalent`, with support for multiple evidence types |
| `source_ids` | Stable evidence IDs |
| `regulatory_status` | `licensed`, `unlicensed`, `unknown`, `not-applicable`; dated evidence required |
| `confidence` | `high`, `medium`, `low` |
| `first_seen` | ISO 8601 documented initial discovery |
| `last_verified` | ISO 8601 classification review date |
| `last_dns_check` | Last DNS check date or null |
| `dns_status` | `resolving`, `nxdomain`, `no-data`, `temporary-error`, `unknown` |
| `review_status` | `pending`, `verified`, `rejected`, `retired` |
| `license_status` | `cleared`, `restricted`, `pending` |
| `match_scope` | `exact-host` or `domain-subtree` |

Evidence entries: stable `evidence_id`, `domain`, `category`, `source_id`, `source_url`, `source_record_locator`, `observed_at`, `retrieved_at`, `evidence_type`, `claim`, `license_status`, `review_note`. No private personal information or explicit media. Empty data is null, never guessed.

Example is synthetic and must **not** enter verified datasets:

```json
{
  "domain": "example.com",
  "category": "gambling",
  "subcategory": "online-casino",
  "country": "PH",
  "ph_relevance": ["philippine-targeted"],
  "source_ids": ["synthetic-001"],
  "regulatory_status": "unknown",
  "confidence": "low",
  "first_seen": null,
  "last_verified": null,
  "last_dns_check": null,
  "dns_status": "unknown",
  "review_status": "pending",
  "license_status": "pending",
  "match_scope": "exact-host"
}
```

## 8. Philippine relevance and classification thresholds

- **Philippine-origin:** documented local ownership, origin or operation.
- **Philippine-targeted:** offerings, pricing, payment methods or communications explicitly aimed at Filipino audiences.
- **Philippine-prevalent:** separately supported usage/traffic evidence; availability does not prove prevalence.

Official local registry or government directive supports PH relevance but may not prove content category or user volume. Filipino language, `.ph` suffix and Philippine-specific payments are supporting signals, not standalone proof. Domain resolution only proves a DNS observation. Keep content confidence and local relevance confidence distinct in evidence. Verified publication requires affirmative, reviewable evidence for both classification and local relevance and redistribution clearance. Medium-confidence candidates must be manually reviewed. Low/unclear candidates remain pending. If names move ownership or content category, re-review rather than assuming permanence.

Reject IP literals, `localhost`, public suffixes, private network names, invalid IDNA, malformed labels, overbroad parent domains and broad shared-service hosts. Maintain allowlist entries with exact scope, rationale, source and review date; when output format cannot honor safe exceptions, omit conflicting broad rules pending review. Protect regulator, recovery, education, banking, payment, CDN, DNS infrastructure and shared hosting. Do not infer exact blocking scope from a single URL path.

## 9. ETL pipeline and implementation contracts

1. **Collect:** HTTPS, bounded timeouts/retries/backoff, size and content-type caps, source-specific headers and rate limits; no automated visits to candidate adult/gambling domains and no fetch of user-submitted URLs. Restrict redirects to avoid SSRF/internal/private destinations.
2. **Extract:** Dedicated source adapters for HTML, CSV, JSON, TXT and PDF. Validate document type and expected table/field headings. Do not scrape all arbitrary hyperlinks. Capture source URL, record position and retrieval timestamp.
3. **Normalize:** Proper URL/hostname parsing, strip allowed schemes, paths and ports after validation, IDNA conversion, lowercase and terminal dot handling. Reject credentials, wildcards and invalid characters. Preserve subdomains; never automatically reduce to apex.
4. **Deduplicate:** Combine records keyed by normalized `(domain, category)`; merge evidence sources without overwriting contradictory claims, preserve first seen and history.
5. **Classify:** Map to controlled category/subcategory and explicitly evidenced Philippine relevance; verify licensing metadata separately from inclusion.
6. **Validate:** Domain syntax, public suffix boundaries, evidence integrity, source rights, DNS observation, matching scope and allowlist interactions. Treat temporary DNS errors as non-deletions.
7. **Review:** Quarantine pending/uncertain candidates; approval promotes only sufficiently evidenced, safe, redistribution-cleared entries. Require reviewed pull request changes.
8. **Build:** Sorted unique UTF-8 LF outputs, deterministic serializers, stable manifest, hashes, category counts, provenance summaries and added/removed change reports. Build staging outputs and publish only if validation passes.
9. **Publish:** Authorized protected-branch workflow and immutable releases; do not republish invalid data. Failed source retrieval never erases previous verified entries.

Proposed CLI: `python main.py collect`, `normalize`, `validate`, `build`, `stats`, `compare`. Fatal validation should return nonzero. Source-specific errors should be recorded and not silently interpreted as empty results.


## 9A. Hybrid automated discovery and publishing policy

**Decision: Hybrid automation.** Scheduled collection is automatic, but approval is risk-based rather than universal. Automated publication is permitted **only** for explicitly allowlisted source adapters and classification mappings that have already passed a supervised trial and maintainer approval. All other discoveries remain pending. A trusted source means a verified source-plus-extraction rule, not unconditional trust in everything that appears on its site.

### Candidate life cycle

`discovered → normalized → deduplicated → validated → {auto-eligible | manual-review | rejected} → verified → staged build → published`

A collector must log its source version, retrieval timestamp, extraction location, content/category claim and Philippine relevance evidence. Previously known verified records are not re-added and sources cannot silently overwrite contradictory information. Rejected or uncertain records never appear in public filtering outputs.

### Automatic approval eligibility

A candidate is auto-eligible **only if all of the following are true**:

1. The specific source ID, collector version and **category-specific mapping** are explicitly approved for auto-publish, and a human-reviewed calibration/sample of its output has demonstrated reliable extraction.
2. The retrieved official or reputable source explicitly identifies the exact hostname as a qualifying adult or online gambling operator; a marketing link, search result or DNS response alone is insufficient.
3. Category and Philippine relevance are independently supported, with recorded evidence URLs/locators and timestamps; regulatory licensing is retained as metadata, never an exclusion.
4. Record and source licenses are cleared for redistribution.
5. Domain normalization, IDNA, public suffix, hostname syntax, DNS observation and matching-scope checks succeed; DNS availability **alone** does not imply content legitimacy.
6. No allowlist, shared hosting/CDN, critical infrastructure, suspicious parent-domain expansion, category conflict, ownership change or false-positive flag is present.
7. No unexpected parser/schema changes, unusual volume spikes, dramatic source shrinkage or destructive change occurs; anomaly thresholds are configurable and conservative.
8. The generated build passes all required validation and format-specific safety tests.

**No default auto-approval for community submissions, search-engine results, certificates, inferred mirrors, unknown sources or adult-domain classification based only on automated keywords.** These enter manual review.

### Reviewer queue and escalation

Save pending candidates with `review_reason`, source and evidence IDs, discovery time, validation results and requested action. Maintainers approve/reject through reviewed pull requests (or an equivalent auditable GitHub workflow). Corrected false positives can be immediately added to allowlists; removed domains require documented reason. Never let an automated collector bypass a blocked/removed record without explicit re-review.

### Safe automatic publication

1. Schedule `collect.yml` **daily** at `0 0 * * *` UTC (08:00 Asia/Manila); allow `workflow_dispatch`. GitHub scheduling is best effort.
2. Collector runs with read-only permissions, generates candidate and validation artifacts.
3. Auto-eligible additions are proposed in a separate machine-generated change; only an explicitly configured, protected approval/publish path can merge/publish them. Enforce GitHub branch protections and a narrowly scoped bot token/GitHub App if required. Never run arbitrary untrusted source or PR code with write permissions.
4. Non-eligible candidates remain in a review artifact/queue. A failure or empty feed **never** deletes existing verified records.
5. Publish deterministic distribution outputs, checksums and a machine-readable changelog only after successful policy and build checks.
6. Preserve a last-known-good release and rollback path. A source being unreachable or domain resolving intermittently does not trigger immediate removal.
7. Revalidate domains and sources periodically; material content/ownership shifts return entries to review rather than blindly inheriting old classifications.

### Proposed policy configuration

```yaml
automation:
  mode: hybrid
  discovery_cron_utc: "0 0 * * *"
  default_new_source_action: manual_review
  default_community_submission_action: manual_review
  reject_on_source_schema_change: true
  block_mass_deletion: true
  require_source_license_clearance: true
  protect_allowlist: true
  auto_publish:
    enabled: true
    trusted_source_ids: [] # explicitly approved per source after supervised trial
    require_all_validation_gates: true
    require_review_for_scope_expansion: true
    require_review_for_conflicts: true
```

Empty `trusted_source_ids` means the system initially **discovers automatically but publishes new domains only through review**. Trusted auto-publish rules may be enabled incrementally after evidence-based testing. This is the intended safe starting behavior.

## 10. Output contracts and consumption

MVP categories: `adult`, `gambling`, `combined`. MVP formats: TXT, CSV, JSON, Hosts and Adblock. Advanced formats after tests: JSONL, RPZ, dnsmasq, Unbound.

| Proposed file | Contract |
|---|---|
| `dist/domains/{adult,gambling,combined}.txt` | One sorted unique hostname per line |
| `dist/json/{adult,gambling,combined}.json` | Array of unique hostname strings |
| `dist/json/metadata.json` | Structured records and references to evidence |
| `dist/csv/{adult,gambling,combined}.csv` | Header and research-friendly classified records |
| `dist/hosts/{adult,gambling,combined}.txt` | `0.0.0.0 hostname` for explicitly enumerated hosts |
| `dist/adblock/{adult,gambling,combined}.txt` | Validated filter syntax with safe matching scope |
| `dist/manifest.json` | Dataset/schema version, SHA-256, source attribution, file sizes, counts, formats |
| `dist/SHA256SUMS` | Checksums for all release files other than checksum file itself |

Planned base: `https://raw.githubusercontent.com/jervilangelo/bantaydns/main/dist/`. These endpoints do not work until distribution files are created.

**Critical scope note:** Hosts entries match explicit hostnames; many Adblock rules such as `||example.com^` also match subdomains. Plain TXT/JSON hostname lists do not encode match scope. By default consumers should perform exact-host checks or consult metadata. Never silently widen a verified exact-host rule into a subtree block. Platform-specific RPZ/dnsmasq/Unbound generation requires independent syntax and semantics testing.

JavaScript illustrative consumption:

```javascript
const response = await fetch('https://raw.githubusercontent.com/jervilangelo/bantaydns/main/dist/json/gambling.json');
if (!response.ok) throw new Error(`Failed: ${response.status}`);
const domains = new Set(await response.json());
```

Python illustrative consumption:

```python
import requests
r = requests.get('https://raw.githubusercontent.com/jervilangelo/bantaydns/main/dist/json/gambling.json', timeout=30)
r.raise_for_status()
domains = set(r.json())
```

Clients should cache last good snapshot, validate manifest/schema/checksum, pin immutable release for reproducible builds and avoid requesting GitHub during every DNS lookup. Hashes need a trusted manifest/tag to provide meaningful authenticity assurance. Do not claim tested integrations with Pi-hole, AdGuard, BIND, PowerDNS, OpenWrt or Unbound until actual tests.

## 11. GitHub Actions and security boundaries

| Workflow | Trigger | Role |
|---|---|---|
| `collect.yml` | Weekly `0 0 * * 1` (UTC) or manual | Read-only candidate collection and artifact/summary |
| `validate.yml` | Pull request / approved changes | No secrets; validate schema, rules, rights, deterministic output and relevant fixture tests |
| `release.yml` | Approved protected branch / authorized manual | Scoped write permission; generate outputs and publish immutable release |

Collector execution never approves data automatically. Review collected candidate artifacts and commit approved CSV changes through PRs. Never use untrusted PR code with write tokens or `pull_request_target` checkout. Pin actions to reviewed SHAs, restrict workflow token scopes, serialize releases, and ensure source-download failures cannot remove verified entries. Revalidate DNS weekly and review staleness, rights and selected external list overlap periodically.

Software milestone versions may use `v0.1.0` to `v1.0.0`; immutable dataset releases should use date-based versions with an explicit same-day revision, e.g. `dataset-2026.12.02.1`. Schemas evolve under semantic versioning. Do not overwrite published tags. Rollback by reverting an approved change or pinning last known good dataset release.

## 12. Quality gates and tests

Prioritize targeted offline tests using synthetic `example.com`-style fixtures. Test source parsing contracts, malformed input, IDNA, public suffix boundaries, subdomain preservation, deduplication with multi-evidence, licensed gambling inclusion, low-confidence quarantine, license-clearance gates, allowlist conflict handling, source failure preservation, deterministic sorting, output syntax, schema validity, actual category counts, checksums and no accidental broad subtree rules. Validate real GitHub workflow behavior before public release. Never fabricate production domains or metrics; no dataset size target substitutes for verification.

Critical release requirements: verified eligible records in both categories; traceable sources; safe matching behavior; correct MVP outputs; working publicly accessible versioned downloads; license texts and attribution; maintainer submission/correction workflow. If a category cannot be responsibly populated, label any preview as incomplete rather than claiming a stable comprehensive release.

## 13. Community contributions and governance

Issue forms for domain submission, false positive, source suggestion and bug report. Require hostname, suggested category, Philippine relevance and public supporting evidence. Reject personal browsing logs, explicit media and credentials. Maintain review decisions and correction reasons. Escalate credible false positives and publish timely corrections. Monitor domain changes/repurposing, research source freshness and report measured overlap with selected international lists. Explain that uniqueness is relative to compared lists, not all global datasets. Do not publish a false-positive rate without a defined audit method.

## 14. Licensing, privacy and operational limits

Proposed code license MIT; **original** domain data and metadata proposed CC0 1.0. Source datasets keep original terms; public availability does not grant redistribution rights. Confirm upstream permissions and attribution before extracting into public builds. Restrict or omit incompatible-derived entries. Publish actual license texts and `SOURCES.md` before releasing data. No user analytics, personal browsing histories or explicit media; avoid unnecessary data retention. Sanitize CSV against formula injection and pipeline inputs against path traversal, SSRF, zip bombs, untrusted binary parsing and workflow permission escalation. Use free GitHub infrastructure as a design target, not a claim of unlimited free capacity.

## 15. Open decisions and dependencies

Name/trademark and branding rights, source availability and terms, actual current PAGCOR registry structure, verified dataset counts, exact publishable categories, final original-data license, DNS client format compatibility and GitHub resource limits require implementation verification. Branding first (Phase 0), technical foundation (Phase 1), sources (Phase 2), pipeline (Phase 3), verified datasets (Phase 4), distribution (Phase 5), automation (Phase 6), launch (Phase 7), continuous enhancement (Phase 8). See [Development Phases](DEVELOPMENT_PHASES.md).
