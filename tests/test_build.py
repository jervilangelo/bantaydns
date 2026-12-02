import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from jsonschema import Draft202012Validator
import pytest
from referencing import Registry, Resource

from src.build import build_distribution, build_files, dns_lists, native_dns_files
from src.release import package_release


ROOT = Path(__file__).resolve().parents[1]
VERSION = "dataset-2026.12.02.1"


def test_build_outputs_have_consistent_counts_metadata_and_integrity():
    files = build_files(ROOT, VERSION)
    manifest = json.loads(files["manifest.json"])
    metadata = json.loads(files["json/metadata.json"])
    statistics = json.loads(files["json/statistics.json"])
    combined = json.loads(files["json/combined.json"])
    assert combined == sorted({row["domain"] for row in metadata["domains"]})
    assert files["domains/combined.txt"].decode().splitlines() == combined
    assert {row["domain"] for row in csv.DictReader(StringIO(files["csv/combined.csv"].decode()))} == set(combined)
    assert manifest["counts"] == statistics["domains"]
    assert manifest["counts"]["combined"] == len(combined)
    assert statistics["evidence_records"] == len(metadata["evidence"])
    assert set(manifest["sources"]) == {row["source_id"] for row in metadata["evidence"]}

    schemas = Registry().with_resources(
        (name, Resource.from_contents(json.loads(files[f"schemas/{name}"])))
        for name in ("domain.schema.json", "evidence.schema.json")
    )
    Draft202012Validator(
        json.loads(files["schemas/metadata.schema.json"]), registry=schemas,
    ).validate(metadata)

    for path, entry in manifest["files"].items():
        assert entry["sha256"] == sha256(files[path]).hexdigest()
        assert entry["bytes"] == len(files[path])
    checksums = dict(
        (path, digest)
        for digest, path in (line.split("  ", 1) for line in files["SHA256SUMS"].decode().splitlines())
    )
    assert checksums == {path: sha256(payload).hexdigest() for path, payload in files.items()
                         if path != "SHA256SUMS"}
    assert build_files(ROOT, VERSION) == files


def test_existing_version_accepts_identical_build_and_rejects_changed_files(tmp_path):
    target = build_distribution(ROOT, VERSION, tmp_path)
    assert build_distribution(ROOT, VERSION, tmp_path) == target
    manifest = target / "manifest.json"
    manifest.write_text("invalid", encoding="utf-8")
    with pytest.raises(ValueError, match="existing version differs"):
        build_distribution(ROOT, VERSION, tmp_path)
    assert manifest.read_text(encoding="utf-8") == "invalid"


@pytest.mark.parametrize("version", ["../dataset", "dataset-2026.02.31.1", "dataset-2026.12.02.0"])
def test_invalid_versions_are_rejected(version):
    with pytest.raises(ValueError):
        build_files(ROOT, version)


def test_adguard_rules_preserve_scope_and_hosts_are_explicit():
    hosts, adguard = dns_lists([
        {"domain": "exact.example.com", "match_scope": "exact-host"},
        {"domain": "tree.example.com", "match_scope": "domain-subtree"},
    ])
    exact, subtree = adguard.decode().splitlines()
    assert re.match(exact[1:-1], "exact.example.com")
    assert not re.match(exact[1:-1], "sub.exact.example.com")
    assert not re.match(exact[1:-1], "exactXexample.com")
    assert subtree == "||tree.example.com^"
    assert hosts.decode().splitlines() == [
        "0.0.0.0 exact.example.com", "0.0.0.0 tree.example.com",
    ]


def test_release_archive_is_reproducible(tmp_path, monkeypatch):
    import src.release

    snapshot = build_distribution(ROOT, VERSION, tmp_path / "snapshots")
    monkeypatch.setattr(src.release, "build_distribution", lambda root, version: snapshot)
    release = package_release(tmp_path, VERSION)
    archive = release / f"{VERSION}.zip"
    original = archive.read_bytes()
    assert package_release(tmp_path, VERSION) == release
    assert archive.read_bytes() == original
    with ZipFile(archive) as bundle:
        assert bundle.read("domains/combined.txt") == (release / "combined.txt").read_bytes()
        assert bundle.testzip() is None


def test_native_resolver_configs_preserve_exact_and_subtree_boundaries():
    files = native_dns_files("combined", [
        {"domain": "exact.example.com", "match_scope": "exact-host"},
        {"domain": "tree.example.com", "match_scope": "domain-subtree"},
        {"domain": "inside.tree.example.com", "match_scope": "exact-host"},
    ])
    rpz = files["rpz/combined.zone"].decode()
    assert "exact.example.com IN CNAME ." in rpz
    assert "*.exact.example.com" not in rpz
    assert "*.tree.example.com IN CNAME ." in rpz
    dnsmasq = files["dnsmasq/combined.conf"].decode()
    assert "host-record=exact.example.com,0.0.0.0,::" in dnsmasq
    assert "address=/tree.example.com/#" in dnsmasq
    unbound = files["unbound/combined.conf"].decode()
    assert 'local-zone: "exact.example.com." transparent' in unbound
    assert 'local-zone: "tree.example.com." always_nxdomain' in unbound
    assert all(b"inside.tree.example.com" not in payload for payload in files.values())
