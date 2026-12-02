"""Build deterministic, versioned artifacts from the reviewed dataset."""

import csv
from datetime import date
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .validate import check_schema, key, load_schema, validate_repository


SCHEMA_VERSION = "1.0.0"
VERSION = re.compile(r"dataset-(\d{4})\.(\d{2})\.(\d{2})\.[1-9]\d*", re.ASCII)


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def csv_bytes(rows: list[dict], fields: list[str]) -> bytes:
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({
            field: json.dumps(value, separators=(",", ":")) if isinstance(value, list) else value
            for field, value in row.items()
        })
    return stream.getvalue().encode("utf-8")


def matching_scopes(rows: list[dict]) -> dict[str, bool]:
    scopes = {}
    for row in rows:
        name = row["domain"]
        scopes[name] = scopes.get(name, False) or row["match_scope"] == "domain-subtree"
    return dict(sorted(scopes.items()))


def dns_lists(rows: list[dict]) -> tuple[bytes, bytes]:
    scopes = matching_scopes(rows)
    hosts = "".join(f"0.0.0.0 {name}\n" for name in sorted(scopes))
    rules = "".join(
        f"||{name}^\n" if scopes[name] else f"/^{name.replace('.', r'\.')}$/\n"
        for name in sorted(scopes)
    )
    return hosts.encode("ascii"), rules.encode("ascii")


def native_dns_files(category: str, rows: list[dict]) -> dict[str, bytes]:
    scopes = matching_scopes(rows)
    rpz = [
        "$TTL 60",
        "@ IN SOA localhost. hostmaster.localhost. (1 60 60 86400 60)",
        "@ IN NS localhost.",
    ]
    dnsmasq = []
    unbound = ["server:"]
    for name, subtree in scopes.items():
        # A nested Unbound zone could override its broader blocking ancestor.
        labels = name.split(".")
        if any(scopes.get(".".join(labels[index:])) for index in range(1, len(labels))):
            continue
        rpz.append(f"{name} IN CNAME .")
        if subtree:
            rpz.append(f"*.{name} IN CNAME .")
            dnsmasq.append(f"address=/{name}/#")
            unbound.append(f'  local-zone: "{name}." always_nxdomain')
        else:
            dnsmasq.append(f"host-record={name},0.0.0.0,::")
            unbound.extend((
                f'  local-zone: "{name}." transparent',
                f'  local-data: "{name}. 60 IN A 0.0.0.0"',
                f'  local-data: "{name}. 60 IN AAAA ::"',
            ))
    return {
        path: ("\n".join(lines) + "\n").encode("ascii")
        for path, lines in (
            (f"rpz/{category}.zone", rpz),
            (f"dnsmasq/{category}.conf", dnsmasq),
            (f"unbound/{category}.conf", unbound),
        )
    }


def build_files(root: Path, version: str) -> dict[str, bytes]:
    match = VERSION.fullmatch(version)
    if not match:
        raise ValueError("version must use dataset-YYYY.MM.DD.N")
    date(*map(int, match.groups()))

    sources, verified_records, evidence_by_id = validate_repository(root)
    domains = sorted(verified_records, key=key)
    evidence = [evidence_by_id[evidence_id] for evidence_id in sorted(evidence_by_id)]
    fields = load_schema(root / "schemas/domain.schema.json").schema["required"]
    groups = {"adult": [], "gambling": [], "combined": domains}
    for row in domains:
        groups[row["category"]].append(row)
    if any(not rows for rows in groups.values()):
        raise ValueError("distribution requires reviewed records in both categories")
    files = {}
    counts = {}
    for category, rows in groups.items():
        hostnames = sorted({row["domain"] for row in rows})
        counts[category] = len(hostnames)
        files[f"domains/{category}.txt"] = ("\n".join(hostnames) + "\n").encode("ascii")
        files[f"json/{category}.json"] = json_bytes(hostnames)
        files[f"csv/{category}.csv"] = csv_bytes(rows, fields)
        files[f"hosts/{category}.txt"], files[f"adblock/{category}.txt"] = dns_lists(rows)
        files.update(native_dns_files(category, rows))
    files["json/metadata.json"] = json_bytes({"domains": domains, "evidence": evidence})
    files["jsonl/metadata.jsonl"] = "".join(
        json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in domains
    ).encode("utf-8")
    files["json/statistics.json"] = json_bytes({"domains": counts, "evidence_records": len(evidence)})
    for name in ("domain", "evidence", "manifest", "metadata"):
        artifact = f"schemas/{name}.schema.json"
        files[artifact] = json_bytes(load_schema(root / artifact).schema)
    files["LICENSE-DATA"] = (root / "LICENSE-DATA").read_text(encoding="utf-8").encode("utf-8")
    attribution = {
        source_id: {field: sources[source_id][field] for field in ("url", "license", "attribution")}
        for source_id in sorted({row["source_id"] for row in evidence})
    }
    credits = [
        "# Dataset attribution", "",
        "BantayDNS evidence claims paraphrase or cite individual facts.",
        "Third-party material retains its own terms.", "",
    ]
    for source in attribution.values():
        license_name = source["license"]
        if license_name == "CC-BY-4.0":
            license_name = "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
        credits.append(f"- [{source['attribution']}]({source['url']}). {license_name}.")
    files["ATTRIBUTION.md"] = ("\n".join(credits) + "\n").encode("utf-8")

    manifest = {
        "dataset_version": version,
        "schema_version": SCHEMA_VERSION,
        "counts": counts,
        "files": {
            path: {
                "format": Path(path).suffix.removeprefix(".") or "text",
                "sha256": sha256(payload).hexdigest(),
                "bytes": len(payload),
            }
            for path, payload in files.items()
        },
        "sources": attribution,
    }
    check_schema(load_schema(root / "schemas/manifest.schema.json"), manifest, "release manifest")
    files["manifest.json"] = json_bytes(manifest)
    files["SHA256SUMS"] = "".join(
        f"{sha256(payload).hexdigest()}  {path}\n" for path, payload in sorted(files.items())
    ).encode("ascii")
    return files


def assert_existing_version(target: Path, files: dict[str, bytes]) -> None:
    if target.is_symlink() or not target.is_dir():
        raise ValueError(f"existing version path is not a directory: {target}")
    items = list(target.rglob("*"))
    paths = {p.relative_to(target).as_posix(): p for p in items if p.is_file()}
    if (any(p.is_symlink() for p in items) or paths.keys() != files.keys()
            or any(paths[name].read_bytes() != payload for name, payload in files.items())):
        raise ValueError(f"existing version differs: {target}; use a new dataset revision")


def build_distribution(root: Path, version: str, dist: Path | None = None) -> Path:
    files = build_files(root, version)
    dist = root / "dist" if dist is None else dist
    dist.mkdir(parents=True, exist_ok=True)
    target = dist / version
    if target.exists() or target.is_symlink():
        assert_existing_version(target, files)
        return target

    # Validate and finish the complete snapshot before exposing its final path.
    with TemporaryDirectory(dir=dist, prefix=".build-") as scratch:
        staged = Path(scratch) / version
        for name, payload in files.items():
            path = staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        try:
            staged.rename(target)
        except OSError:
            if not target.exists():
                raise
            assert_existing_version(target, files)
    return target
