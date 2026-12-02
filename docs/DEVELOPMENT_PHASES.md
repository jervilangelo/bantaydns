# BantayDNS — Development Phases

No day or time estimates. Each phase has implementation tasks, tangible deliverables and objective completion gates. See [Master Blueprint](MASTER_BLUEPRINT.md).

## Phase 0 — Branding, logos and marketing

**Goal:** Establish a professional, recognizable Philippine-focused identity.

- [ ] Verify trademark and third-party artwork provenance. The approved descriptor is in use.
- [x] Preserve the supplied primary mark and deliver stacked, dark-mode and favicon variants.
- [x] Deliver SVG and PNG variants for light, dark and monochrome use.
- [x] Document palette, typography and usage in the branding guide.
- [x] Integrate the theme-aware README lockup and produce the social preview PNG.
- [ ] Apply the social preview through the GitHub repository settings.
- [x] Define audiences and release channels in the branding guide.
- [x] Prepare public README, release notes and developer contribution materials.
- [x] Base published coverage claims on validated release counts.

**Deliverables:** Branding kit, logos, logo usage guidelines, marketing plan, launch assets, `assets/branding/`.

**Complete when:** The project identity is consistent, reusable and approved.

## Phase 1 — Project initialization

**Goal:** Establish reproducible repository and data contracts.

- [x] Initialize public repository and Python 3.12 project.
- [x] Define repository layout, dependency management, configuration and CLI framework.
- [x] Specify adult/gambling categories, exclusions and Philippine relevance rules.
- [x] Define canonical domain/evidence CSV schemas and JSON output schemas.
- [x] Adopt MIT for original software and CC0 1.0 for original dataset contributions.
- [x] Integrate the existing logo in the README and document setup, contribution and licensing status.
- [x] Implement and test offline hostname normalization, public suffix guards, schema validation and evidence-preserving deduplication.
- [x] Separate pending and verified records and require evidence, redistribution clearance and scope review for verified data.
- [x] Establish hybrid discovery configuration with manual review defaults and automatic publication disabled.
- [x] Add focused tests and gitignore.

**Deliverables:** Repository foundation, classification policy, schemas, basic CLI.

**Complete when:** A developer can set up the project and read its data contracts.

## Phase 2 — Data source research

**Goal:** Identify verifiable, legally reusable Philippine-specific inputs.

- [x] Verify the two PAGCOR domain registries and identify relevant NTC policy.
- [x] Document the PAGCOR offshore warning as the official domain-bearing alternative for dated gambling leads. A public NTC hostname attachment remains unverified.
- [x] Evaluate Citizen Lab PH, OONI, iMAP, academic and market research.
- [x] Identify adult and licensed/unlicensed gambling domain candidate sources.
- [x] Review international datasets for comparison, not automatic copying.
- [x] Document source URLs, observed formats, known terms and classification limitations.
- [x] Document limited reuse for individual hostname facts from the enabled PAGCOR feeds. Keep broader redistribution and unresolved feeds outside ingestion.
- [x] Record a source registry with attribution, dates and parser specifications.
- [x] Keep ingestion disabled for feeds with unresolved rights or insufficient domain-level evidence.

**Deliverables:** Source registry, [source inventory, evidence and licensing policy](../SOURCES.md).

**Complete when:** Each enabled source has a reliable extraction approach and documented redistribution rights.

## Phase 3 — Data engineering pipeline

**Goal:** Turn source inputs into reviewable normalized candidates.

- [x] Implement the first source-specific collectors for PAGCOR’s PDF registries and HTML warning, with JSON batches for manual review.
- [x] Cover all enabled sources and preserve the contracts for adding further adapters after source clearance.
- [x] Reuse safe hostname parsing, IDNA, public suffix validation and normalization in the first collectors.
- [x] Reconcile batches and existing candidates by domain/category while preserving evidence and prior rejections.
- [x] Gate eligibility on separate evidence for each claimed Philippine relevance type.
- [x] Validate content category, matching scope, source rights and recorded DNS observations.
- [x] Enforce the allowlist and route uncertain or shared-infrastructure candidates to manual review.
- [x] Bound fetch retries, surface source failures, and keep review output deterministic.
- [x] Implement auto-eligible, manual-review and rejected decisions without changing canonical records.
- [x] Configure per-category trusted sources, independent-publisher thresholds and source count anomaly bounds.
- [x] Route unapproved sources, discovery leads and community submissions to manual review.
- [x] Run synthetic parser tests and live smoke tests for the three PAGCOR collectors.

**Deliverables:** Working Python collectors, normalization, verification and review pipeline.

**Complete when:** Source data yields reviewable candidates without altering verified records on a failed collection.

## Phase 4 — Initial dataset creation

**Goal:** Curate high-quality adult and gambling domains with verified PH relevance.

- [x] Collect and triage hostname leads from the official authorization registries and the dated offshore warning.
- [x] Review casino, sports betting, e-sabong, bingo, poker, slots, affiliate and mirror evidence. Promote qualifying bingo and sportsbook hosts and retain unconfirmed leads.
- [x] Add historical Philippine adult discovery leads to the local review queue.
- [x] Verify Philippine prevalence for the initial adult record using domain-level audience evidence.
- [x] Record separate classification and Philippine relevance evidence for every verified record.
- [x] Keep regulatory status as evidence-backed metadata and retain both licensed and potentially unlicensed gambling leads.
- [x] Check exact-host scope, source rights, DNS observations and allowlist conflicts for the initial records.
- [x] Promote qualifying adult and gambling records. Keep remaining leads in local review.
- [x] Report counts from the reviewed records and evidence.

**Deliverables:** `data/verified/adult.csv`, `gambling.csv`, `evidence.csv`, pending review dataset.

**Complete when:** Both categories have genuine verified, redistribution-cleared records; otherwise label pre-release coverage limitations.

## Phase 5 — Developer distribution

**Goal:** Publish simple, predictable, safe data formats.

- [x] Generate category and combined TXT, CSV and JSON outputs in a versioned local preview.
- [x] Generate explicit hosts mappings and scope-safe AdGuard DNS rules.
- [x] Generate structured metadata and include its JSON Schema in the local preview.
- [x] Publish distribution assets and verify unauthenticated downloads.
- [x] Generate a deterministic manifest, SHA-256 checksums, attribution and measured statistics.
- [x] Document exact-host and subtree matching and format limitations.
- [x] Provide JavaScript and Python consumption examples.
- [x] Document immutable versioning, local caching and rollback.

**Deliverables:** `dist/` MVP formats, manifest, integrity file and schema.

**Complete when:** Outputs validate and can be consumed without accounts or API keys.

## Phase 6 — DevOps and automation

**Goal:** Operate via GitHub using safe, review-gated automation.

- [x] Configure scheduled read-only collection at 08:00 Asia/Manila and verify a manual run.
- [ ] Calibrate a redistribution-cleared candidate source and enable trusted-source auto-publication only after supervised trials.
- [ ] Automatically propose approved additions after a source qualifies for trusted automation.
- [x] Route uncertain or conflicting candidates through local review. Scheduled runs publish only aggregate reports.
- [x] Run schema, policy and output validation on pull requests and main.
- [x] Require contributor PR checks and review for changes to main, with repository-owner dispatch for publication.
- [x] Pin workflow actions and isolate write permission in the manually dispatched publish job.
- [x] Automate deterministic packaging, checksums, immutable publication and statistics from reviewed main.
- [x] Report additions/removals relative to the previous version and summarize source failures.
- [x] Schedule weekly DNS and staleness checks and summarize daily source reliability.
- [x] Test failure preservation, anomaly and allowlist gates, and verify the end-to-end release.

**Deliverables:** `collect.yml`, `validate.yml`, `release.yml`, reports and automated maintenance.

**Complete when:** Trusted candidates can safely flow to an approved automatic publication path, uncertain candidates require review, and failed scans never corrupt verified data. No paid infrastructure is used.

## Phase 7 — Public release

**Goal:** Ship a verified, developer-ready BantayDNS release.

- [x] Validate evidence, rights, category content, matching scopes and release files.
- [x] Verify GitHub Raw CSVs and download and checksum immutable assets anonymously.
- [x] Publish measured counts, license files and source attributions.
- [x] Provide domain submission, false-positive, source suggestion and bug issue forms.
- [x] Publish contribution and consumer instructions.
- [x] Publish the first immutable release with reviewed records in both categories and explicitly limited coverage.
- [x] Publish branding assets and release documentation.

**Deliverables:** First stable release, public downloadable datasets, community intake system.

**Complete when:** External developers can consume verified files, reproduce checksums and report corrections.

## Phase 8 — Community and expansion

**Goal:** Maintain data quality and improve downstream interoperability.

- [ ] Triage contributions, verify new records and resolve false positives.
- [x] Run the first weekly-workflow DNS and staleness audit. Ownership and purpose checks continue when changes are reported.
- [ ] Expand reputable Philippine research sources and documented coverage.
- [x] Measure exact-host overlap against two pinned upstream lists and document comparison limits.
- [x] Add JSONL, RPZ, dnsmasq and Unbound outputs. Validate resolver syntax with BIND, dnsmasq and Unbound and test scope boundaries with fixtures.
- [ ] Explore upstream contributions and interoperability improvements.
- [x] Retain the two categories and use GitHub releases and documentation as the public entry points.
- [x] Keep source attribution and reuse scopes public and use GitHub-hosted workflows on the public repository.

**Deliverables:** Ongoing audited updates, new formats and coverage reports.

**Complete when:** Continuous maintenance is established; no fixed end state.

## Suggested milestones

| Phase | Milestone |
|---|---|
| 0 | Branding kit |
| 1 | v0.1.0 foundation |
| 2 | v0.2.0 source inventory |
| 3 | v0.3.0 collection pipeline |
| 4 | v0.4.0 verified dataset |
| 5 | v0.5.0 distribution |
| 6 | v0.6.0 automated publishing |
| 7 | v1.0.0 public release |
| 8 | v1.x maintenance and expansion |

Software versions are proposed milestones; datasets should use distinct, immutable versioned snapshots. Checked items indicate completed work.
