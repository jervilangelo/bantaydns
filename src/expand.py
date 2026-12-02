"""Synchronize licensed category packs and package a versioned public snapshot."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import file_digest, sha256
from ipaddress import ip_address
import json
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener
from zipfile import ZipFile, ZIP_DEFLATED

from .build import VERSION, dns_lists, native_dns_files
from .collect import NoRedirects
from .normalize import normalize_domain, uses_private_suffix
from .release import package_release
from .validate import covers, load_config, validate_repository


OWNER = "jervilangelo/bantaydns"
MAINTAINER_CATEGORIES = ("adult", "gambling")
PERMITTED_HOSTS = {"blocklistproject.github.io", "raw.githubusercontent.com"}
MAX_BYTES = 64 * 1024 * 1024
CATEGORIES = {"adult", "gambling", "nsfw"}
PROTECTED_LABELS = {"gov", "edu", "mil", "bank", "health", "hospital"}
ARTIFACT_TYPES = {
    "txt": ("txt", "exact-host"), "json": ("json", "exact-host"),
    "csv": ("csv", "explicit"), "jsonl": ("jsonl", "explicit"),
    "hosts": ("hosts.txt", "exact-host"), "adguard": ("adguard.txt", "explicit"),
    "rpz": ("zone", "explicit"), "dnsmasq": ("dnsmasq.conf", "explicit"),
    "unbound": ("unbound.conf", "explicit"),
}
LICENSE_URLS = {
    "blocklist-project-unlicense": "https://raw.githubusercontent.com/blocklistproject/Lists/main/LICENSE",
    "hosts-vn-mit": "https://raw.githubusercontent.com/bigdargon/hostsVN/master/LICENSE",
    "hagezi-gpl-3": "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/LICENSE",
}


def download(url: str) -> bytes:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in PERMITTED_HOSTS:
        raise ValueError("unreviewed upstream download host")
    request = Request(url, headers={"User-Agent": "BantayDNS blocklist synchronization"})
    opener = build_opener(NoRedirects())
    for attempt in range(3):
        try:
            with opener.open(request, timeout=30) as response:
                if response.headers.get_content_type() == "text/html":
                    raise ValueError("upstream returned HTML")
                payload = response.read(MAX_BYTES + 1)
            if not 0 < len(payload) <= MAX_BYTES:
                raise ValueError("empty or oversized upstream snapshot")
            return payload
        except HTTPError as exc:
            if exc.code not in {408, 429, 500, 502, 503, 504} or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def parse(payload: bytes, syntax: str) -> tuple[dict[str, bool], Counter]:
    rows = {}
    counts = Counter()
    if syntax not in {"hosts", "domain", "subtree"}:
        raise ValueError("unrecognized upstream format")
    for raw in payload.decode("utf-8-sig").splitlines():
        fields = raw.partition("#")[0].strip().split()
        if not fields or fields[0].startswith(("!", ";")):
            continue
        try:
            if syntax == "hosts":
                address = ip_address(fields.pop(0))
                if not fields or not (address.is_unspecified or address.is_loopback):
                    raise ValueError("not a blocking hosts record")
            elif len(fields) != 1:
                raise ValueError("expected one hostname")
        except ValueError:
            counts["invalid"] += 1
            continue
        for field in fields:
            wildcard = field.startswith("*.")
            token = field[2:] if wildcard else field
            try:
                if (wildcard and syntax != "subtree") or "/" in token or ":" in token:
                    raise ValueError("hostname or scope is outside the approved source format")
                hostname = normalize_domain(token)
            except ValueError:
                counts["invalid"] += 1
                continue
            counts["duplicates"] += hostname in rows
            rows[hostname] = rows.get(hostname, False) or wildcard or syntax == "subtree"
    return rows, counts


def validate_sources(config: dict) -> None:
    for name, rule in config["sources"].items():
        if (not re.fullmatch(r"[a-z0-9-]+", name) or rule["category"] not in CATEGORIES
                or rule["license"] not in {"MIT", "Unlicense", "GPL-3.0"}
                or (rule["license"] == "GPL-3.0") != (rule["category"] == "nsfw")
                or not 0 < rule["minimum"] <= rule["maximum"]):
            raise ValueError(f"invalid approval rule for {name}")


def snapshots(config: dict, previous: Path | None) -> tuple[dict, dict, dict]:
    prior, old_health, licenses = {}, {}, {}
    if previous and previous.is_file():
        with ZipFile(previous) as archive:
            old_health = json.loads(archive.read("sources.json"))
            for name, rule in config["sources"].items():
                if old_health.get(name, {}).get("policy") == rule and f"{name}.json" in archive.namelist():
                    prior[name] = json.loads(archive.read(f"{name}.json"))
            for name in LICENSE_URLS:
                if f"licenses/{name}.txt" in archive.namelist():
                    licenses[name] = archive.read(f"licenses/{name}.txt")

    def refresh(entry):
        name, rule = entry
        previous_rows = prior.get(name)
        try:
            payload = download(rule["url"])
            header = payload[:2048].decode("utf-8-sig", errors="replace")
            if name == "blocklist-project-adult" and "# License: MIT" not in header:
                raise ValueError("the file's declared MIT license changed")
            if name == "hagezi-nsfw" and "Domains (without subdomains)" not in header:
                raise ValueError("HaGeZi format declaration changed")
            parsed, metrics = parse(payload, rule["format"])
            if not rule["minimum"] <= len(parsed) <= rule["maximum"]:
                raise ValueError("source size outside approved bounds")
            if metrics["invalid"] > max(30, len(parsed) // 20):
                raise ValueError("unexpected malformed-entry rate")
            if previous_rows and not len(previous_rows) * .75 <= len(parsed) <= len(previous_rows) * 1.35:
                raise ValueError("source size changed unexpectedly")
            if previous_rows and len(parsed.keys() & previous_rows.keys()) < len(previous_rows) * .70:
                raise ValueError("source hostname turnover exceeded bounds")
            return name, parsed, {
                "status": "fresh", "checksum": sha256(payload).hexdigest(),
                "source_entries": len(parsed), **metrics, "policy": rule,
            }
        except (OSError, ValueError) as exc:
            status = "cached" if previous_rows else "quarantined"
            return name, previous_rows or {}, {
                **old_health.get(name, {}), "status": status, "reason": type(exc).__name__, "policy": rule,
            }

    with ThreadPoolExecutor(max_workers=5) as workers:
        results = list(workers.map(refresh, config["sources"].items()))
    for name, url in LICENSE_URLS.items():
        if name not in licenses:
            try:
                licenses[name] = download(url)
            except (OSError, ValueError):
                continue
    required_notice = {"blocklist-project-gambling": "blocklist-project-unlicense",
                       "stevenblack-adult": "hosts-vn-mit", "stevenblack-gambling": "hosts-vn-mit",
                       "hagezi-nsfw": "hagezi-gpl-3"}
    accepted, health = {}, {}
    for name, rows, status in results:
        if (notice := required_notice.get(name)) and notice not in licenses:
            rows, status = {}, {**status, "status": "quarantined", "reason": "license notice unavailable"}
        accepted[name], health[name] = rows, status
    return accepted, health, licenses


def allowed(domain: str, subtree: bool, rules: list[dict]) -> bool:
    record = {"domain": domain, "match_scope": "domain-subtree" if subtree else "exact-host"}
    return not (
        len(domain) > 237
        or domain.endswith((".ac.uk", ".nhs.uk", ".ac.jp"))
        or PROTECTED_LABELS.intersection(domain.split("."))
        or uses_private_suffix(domain)
        or any(covers(rule, domain) or covers(record, rule["domain"]) for rule in rules)
    )


def packed_json(value) -> bytes:
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode()


def publish_files(target: Path, dataset: str, records: dict, tag: str, license_label: str) -> dict:
    hostnames = sorted(records)
    exact_hosts = [host for host in hostnames if not records[host][0]]
    rows = [{"domain": domain, "match_scope": "domain-subtree" if records[domain][0] else "exact-host",
             "source_ids": sorted(records[domain][1])} for domain in hostnames]
    _, adguard = dns_lists(rows)
    native = native_dns_files(dataset, rows)
    txt = "".join(f"{host}\n" for host in exact_hosts).encode("ascii")
    formats = {
        "txt": txt, "json": packed_json(exact_hosts),
        "hosts": "".join(f"0.0.0.0 {host}\n" for host in exact_hosts).encode("ascii"),
        "adguard": adguard,
        "jsonl": b"".join(packed_json(row) for row in rows),
        "csv": ("domain,match_scope,source_ids\n" + "".join(
            f"{row['domain']},{row['match_scope']},{';'.join(row['source_ids'])}\n" for row in rows
        )).encode("ascii"),
        "rpz": native[f"rpz/{dataset}.zone"],
        "dnsmasq": native[f"dnsmasq/{dataset}.conf"],
        "unbound": native[f"unbound/{dataset}.conf"],
    }
    entries = {}
    for fmt, payload in formats.items():
        suffix, scope = ARTIFACT_TYPES[fmt]
        filename = f"{dataset}.{suffix}"
        (target / filename).write_bytes(payload)
        if not payload or fmt == "json" and not exact_hosts:
            (target / filename).unlink()
            continue
        entries[fmt] = {"name": filename, "bytes": len(payload), "sha256": sha256(payload).hexdigest(),
                        "count": len(exact_hosts if scope == "exact-host" else hostnames),
                        "url": f"https://github.com/{OWNER}/releases/download/{tag}/{filename}",
                        "latest_url": f"https://github.com/{OWNER}/releases/latest/download/{filename}",
                        "scope": scope}
    return {"count": len(hostnames), "license": license_label, "formats": entries}


def synchronize(root: Path, tag: str, previous: Path | None, prior_manifest: Path | None) -> tuple[Path | None, dict]:
    if not VERSION.fullmatch(tag):
        raise ValueError("invalid dataset tag")
    config = load_config(root / "config/expanded.yml")
    validate_sources(config)
    _, verified, verified_evidence = validate_repository(root)
    settings = load_config(root / "config/settings.yml")
    rules = settings["allowlist"] + [
        {"domain": normalize_domain(host), "match_scope": "domain-subtree"} for host in config["protected"]
    ]
    imports, health, notices = snapshots(config, previous)
    # Apply current policy to cached snapshots as well as fresh data.
    counters = Counter()
    groups = {name: {} for name in (
        "global-adult", "global-gambling", "global-nsfw", "global-combined", "expanded-combined",
        "philippine-adult", "philippine-gambling", "philippine-combined",
    )}

    def insert(group, host, subtree, name):
        current, provenance = group.setdefault(host, (subtree, set()))
        provenance.add(name)
        if subtree and not current:
            group[host] = (True, provenance)

    unique_imported = set()
    for name, rows in imports.items():
        category = config["sources"][name]["category"]
        cleared = 0
        for host, subtree in rows.items():
            if not allowed(host, subtree, rules):
                counters["quarantined"] += 1
                continue
            cleared += 1
            unique_imported.add(host)
            insert(groups[f"global-{category}"], host, subtree, name)
            if category != "nsfw":
                insert(groups["global-combined"], host, subtree, name)
                insert(groups["expanded-combined"], host, subtree, name)
        health[name]["approved"] = cleared

    manual_metrics = Counter()
    maintainer_hosts = set()
    maintainer_entries = 0
    for category in MAINTAINER_CATEGORIES:
        source = f"bantaydns-maintainer-{category}"
        manual_path = root / "data/maintainer" / f"{source}.txt"
        maintained, metrics = parse(manual_path.read_bytes(), "domain")
        manual_metrics.update(metrics)
        for host, subtree in maintained.items():
            if not allowed(host, subtree, rules):
                counters["quarantined"] += 1
                continue
            maintainer_hosts.add(host)
            maintainer_entries += 1
            for group in (f"global-{category}", "global-combined", "expanded-combined"):
                insert(groups[group], host, subtree, source)
    counters["maintainer"] = len(maintainer_hosts)
    for record in verified:
        host, category = record["domain"], record["category"]
        subtree = record["match_scope"] == "domain-subtree"
        for group in (f"philippine-{category}", "philippine-combined", "expanded-combined"):
            insert(groups[group], host, subtree, "bantaydns-philippine-verified")

    fingerprint = sha256()
    fingerprint.update(packed_json([verified, verified_evidence]))
    for name, notice in sorted(notices.items()):
        fingerprint.update(packed_json([name, sha256(notice).hexdigest()]))
    for name, group in sorted(groups.items()):
        for host, (scope, ids) in sorted(group.items()):
            fingerprint.update(packed_json([name, host, scope, sorted(ids)]))
    old = json.loads(prior_manifest.read_text(encoding="utf-8")) if prior_manifest and prior_manifest.is_file() else {}
    stats = {**counters, "total": len(groups["expanded-combined"]), "adult": len(
        groups["global-adult"].keys() | groups["philippine-adult"].keys()),
        "gambling": len(groups["global-gambling"].keys() | groups["philippine-gambling"].keys()),
        "other_nsfw": len(groups["global-nsfw"]),
        "philippine_verified": len(groups["philippine-combined"]),
        "imported": len(unique_imported),
        "duplicates": sum(h.get("duplicates", 0) for h in health.values()) + manual_metrics["duplicates"]
           + sum(h["approved"] for n,h in health.items() if config["sources"][n]["category"] != "nsfw")
           + maintainer_entries + len(groups["philippine-combined"]) - len(groups["expanded-combined"]),
        "invalid": sum(h.get("invalid", 0) for h in health.values()) + manual_metrics["invalid"]}
    old_hosts = set()
    if previous and previous.is_file():
        with ZipFile(previous) as archive:
            if "expanded-domains.txt" in archive.namelist():
                old_hosts = set(archive.read("expanded-domains.txt").decode("ascii").splitlines())
    stats["added"] = len(groups["expanded-combined"].keys() - old_hosts)
    stats["removed"] = len(old_hosts - groups["expanded-combined"].keys())
    # Preserve last published state on licensing or upstream failures.
    for name, info in old.get("sources", {}).items():
        if info.get("approved", 0) and name in health and health[name]["status"] == "quarantined":
            raise ValueError(f"previously published source {name} has no usable cached snapshot")
    meta = {"version": tag, "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "fingerprint": fingerprint.hexdigest(), "statistics": stats, "sources": health,
            "datasets": {}}
    if old.get("fingerprint") == meta["fingerprint"]:
        return None, meta
    target = package_release(root, tag)
    license_label = "BantayDNS CC0 and upstream MIT/Unlicense notices, as applicable"
    for name, group in groups.items():
        if group:
            label = "GPL-3.0 (HaGeZi; separate collection)" if name == "global-nsfw" else (
                "BantayDNS CC0 and attributed evidence" if name.startswith("philippine-") else license_label)
            meta["datasets"][name] = publish_files(target, name, group, tag, label)
    from .notices import write_notices
    write_notices(root, target, config, notices)
    (target / "website.json").write_bytes(packed_json(meta))
    with ZipFile(target / "upstream-state.zip", "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("sources.json", packed_json(health))
        for name, rows in imports.items():
            if rows:
                archive.writestr(f"{name}.json", packed_json(rows))
        for name, notice in sorted(notices.items()):
            archive.writestr(f"licenses/{name}.txt", notice)
        archive.write(target / "expanded-attribution.txt", "ATTRIBUTION.txt")
        archive.writestr("expanded-domains.txt", "\n".join(sorted(groups["expanded-combined"])) + "\n")
    with (target / "release-sha256sums.txt").open("w", encoding="ascii", newline="\n") as sums:
        for asset in sorted(target.iterdir(), key=lambda item: item.name):
            if asset.name == "release-sha256sums.txt":
                continue
            with asset.open("rb") as stream:
                sums.write(f"{file_digest(stream, 'sha256').hexdigest()}  {asset.name}\n")
    return target, meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--previous-metadata", type=Path)
    args = parser.parse_args()
    path, meta = synchronize(Path(__file__).resolve().parents[1], args.version, args.previous, args.previous_metadata)
    print(json.dumps({"output": str(path) if path else None, "statistics": meta["statistics"],
                      "sources": {name: value["status"] for name, value in meta["sources"].items()}}))
