# BantayDNS

**Safer internet for Filipinos. Built on biblical principles. Open to everyone.**

Philippine-focused · Developer-first · Community-driven · Open-source

BantayDNS is a free, open-source DNS blocklist project designed to identify pornography, online gambling, and other websites that promote content contrary to biblical standards of morality, with a particular focus on the Philippine digital landscape.

Through planned automated discovery and community-driven verification, BantayDNS aims to identify newly emerging and widely used websites among Filipino audiences, providing regularly updated, reliable datasets that help developers, organizations, families, and individuals create safer online environments. **Automated monitoring and continuous distribution are planned and not yet operational.**

Initial classification covers pornography and all forms of online gambling, including PAGCOR-licensed platforms. Inclusion does not imply illegal operation. Other categories require explicit, reviewable policies.

The data is intended for developers, researchers, network administrators, families, institutions and filtering projects, regardless of religious affiliation. Consumers decide which categories to use and how to enforce them. BantayDNS is a data provider, not a DNS resolver or filtering application.

## Status

**Planning / pre-release.** No verified dataset, working collectors, automated workflows or public distribution files have been published as part of this documentation package. Coverage and compatibility claims will be based on actual results.

## Scope

| Dataset | Coverage |
|---|---|
| Adult | Pornography, explicit-content platforms and dedicated affiliates |
| Gambling | Licensed and unlicensed online gambling, betting, e-sabong, casinos, lotteries, dedicated affiliates and mirrors |
| Combined | Union of verified adult and gambling records |
| Metadata | Classification, Philippine relevance, evidence and review status |

Legitimate medical, educational, recovery, government and shared infrastructure domains are excluded from blanket blocking. A PAGCOR license is metadata, not an exemption.

## Planned developer access

Once released, datasets will be accessible without an account or API key. The planned base URL is `https://raw.githubusercontent.com/jervilangelo/bantaydns/main/dist/` (not yet operational).

| Planned path | Format |
|---|---|
| `domains/{adult,gambling,combined}.txt` | One hostname per line |
| `json/{adult,gambling,combined}.json` | Domain arrays |
| `json/metadata.json` | Structured records |
| `csv/combined.csv` | Research records |
| `hosts/combined.txt` | Hosts mappings |
| `adblock/combined.txt` | Compatible filter rules |
| `manifest.json`, `SHA256SUMS` | Release information and integrity |

Use versioned releases for reproducibility and cache downloads locally. Advanced DNS formats are planned after the MVP. Matching behavior depends on the consuming platform.

## Roadmap

| Phase | Work |
|---|---|
| 0 | Branding, logos and marketing |
| 1 | Project initialization |
| 2 | Data source research |
| 3 | Data engineering pipeline |
| 4 | Initial verified dataset |
| 5 | Developer distribution |
| 6 | DevOps and automation |
| 7 | Public release |
| 8 | Community and ecosystem expansion |

## Documentation

- [Master technical blueprint](docs/MASTER_BLUEPRINT.md)
- [Development phases and acceptance criteria](docs/DEVELOPMENT_PHASES.md)

## Contributing

Use [GitHub Issues](https://github.com/jervilangelo/bantaydns/issues) to propose sources, domain classifications or corrections when submissions are enabled. Provide hostnames and public evidence, not explicit media, personal browsing data or credentials. Records require review before publication.

## Licensing

Proposed: MIT for original software and CC0 1.0 for original dataset contributions. Third-party data retains its applicable terms; no unrestricted redistribution is promised until rights are verified and license files are published.

**Built for the Philippines. Open to the world.**
