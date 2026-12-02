import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

from src.validate import validate_repository


ROOT = Path(__file__).resolve().parents[1]
GAMBLING = "data/verified/gambling.csv"
EVIDENCE = "data/verified/evidence.csv"
CANDIDATES = "data/pending/candidates.csv"
PENDING_EVIDENCE = "data/pending/evidence.csv"


@pytest.fixture
def repository(tmp_path):
    for directory in ("config", "schemas", "data"):
        shutil.copytree(ROOT / directory, tmp_path / directory)
    return tmp_path


def append_record(root, relative_path, row):
    with (root / relative_path).open("r+", encoding="utf-8", newline="") as stream:
        fields = next(csv.reader(stream))
        stream.seek(0, 2)
        csv.DictWriter(stream, fieldnames=fields).writerow({
            key: json.dumps(value) if isinstance(value, list) else value
            for key, value in row.items()
        })


def add_evidence(root, evidence_type, path=EVIDENCE, source_id="test-source"):
    append_record(root, path, {
        "evidence_id": evidence_type,
        "domain": "sub.example.com",
        "category": "gambling",
        "source_id": source_id,
        "source_url": "https://example.org/public-record",
        "source_record_locator": "row 1",
        "observed_at": "2026-01-01",
        "retrieved_at": "2026-01-02",
        "evidence_type": evidence_type,
        "claim": "Synthetic test evidence.",
        "license_status": "cleared",
        "review_note": None,
    })


def set_source(root, kind="official"):
    path = root / "config/sources.yml"
    sources = yaml.safe_load(path.read_text(encoding="utf-8"))
    sources["sources"]["test-source"] = {
        "publisher": "Synthetic source",
        "url": "https://example.org",
        "kind": kind,
        "enabled": True,
        "license": "Synthetic rights for test",
        "license_status": "cleared",
        "permitted_usage": "Redistribution for fixture",
        "attribution": "Synthetic attribution",
        "format": "csv",
        "extractor_version": None,
        "retrieval_cadence": None,
        "last_success": None,
        "reviewed_at": "2026-01-02",
        "checksum": None,
    }
    path.write_text(yaml.safe_dump(sources), encoding="utf-8")


def verified_record(**changes):
    return {
        "domain": "sub.example.com",
        "category": "gambling",
        "subcategory": "online-casino",
        "country": "PH",
        "ph_relevance": ["philippine-targeted"],
        "source_ids": ["classification", "philippine-targeted", "regulatory-licensed"],
        "regulatory_status": "licensed",
        "confidence": "high",
        "first_seen": "2026-01-01",
        "last_verified": "2026-01-03",
        "last_dns_check": None,
        "dns_status": "unknown",
        "review_status": "verified",
        "license_status": "cleared",
        "match_scope": "exact-host",
        **changes,
    }


def add_verified(root, record, kind="official"):
    set_source(root, kind)
    for evidence_type in record["source_ids"]:
        add_evidence(root, evidence_type)
    append_record(root, GAMBLING, record)


def test_repository_foundation():
    validate_repository(ROOT)


def test_licensed_gambling_remains_eligible_without_a_dns_observation(repository):
    add_verified(repository, verified_record())
    validate_repository(repository)


def test_candidate_only_source_cannot_support_verified_record(repository):
    add_verified(repository, verified_record())
    path = repository / "config/sources.yml"
    registry = yaml.safe_load(path.read_text(encoding="utf-8"))
    registry["sources"]["test-source"]["candidate_only"] = True
    path.write_text(yaml.safe_dump(registry), encoding="utf-8")
    with pytest.raises(ValueError, match="candidate-only source"):
        validate_repository(repository)


@pytest.mark.parametrize(("changes", "error"), [
    ({"category": "adult"}, "subcategory"),
    ({"category": "other"}, "category"),
    ({"subcategory": "pornography"}, "subcategory"),
    ({"country": "US"}, "country"),
    ({"ph_relevance": ["ph-suffix"]}, "ph_relevance"),
    ({"ph_relevance": ["philippine-targeted", "philippine-origin"]}, "philippine-origin"),
    ({"source_ids": ["Bad ID"]}, "evidence_id"),
    ({"review_status": "pending"}, "only reviewed and verified"),
    ({"license_status": "restricted"}, "redistribution clearance"),
    ({"last_verified": "2026-02-30"}, "last_verified"),
    ({"last_verified": None}, "classification review date"),
    ({"dns_status": "resolving"}, "DNS check date"),
    ({"match_scope": "wildcard"}, "match_scope"),
    ({"match_scope": "domain-subtree"}, "scope-review"),
])
def test_verified_validation_gates(repository, changes, error):
    add_verified(repository, verified_record(**changes))
    with pytest.raises(ValueError, match=error):
        validate_repository(repository)


def test_search_results_cannot_prove_classification(repository):
    add_verified(repository, verified_record(), kind="search")
    with pytest.raises(ValueError, match="missing qualifying evidence.*classification"):
        validate_repository(repository)


def test_dns_resolution_does_not_substitute_for_evidence(repository):
    add_verified(repository, verified_record(
        source_ids=[], last_dns_check="2026-01-02", dns_status="resolving",
    ))
    with pytest.raises(ValueError, match="missing qualifying evidence.*classification"):
        validate_repository(repository)


def test_candidate_can_record_an_unknown_source_for_manual_review(repository):
    add_evidence(repository, "discovery-lead", PENDING_EVIDENCE, "unknown-source")
    append_record(repository, CANDIDATES, {
        **verified_record(
            ph_relevance=[], source_ids=["discovery-lead"], regulatory_status="unknown",
            confidence="low", last_verified=None, review_status="pending", license_status="pending",
        ),
        "review_reason": "Source and classification need review",
        "discovered_at": "2026-01-02",
        "validation_results": ["hostname valid"],
        "requested_action": "manual-review",
    })
    validate_repository(repository)

    append_record(repository, GAMBLING, verified_record(source_ids=["discovery-lead"]))
    with pytest.raises(ValueError, match="evidence ID discovery-lead"):
        validate_repository(repository)


def test_evidenced_subtree_cannot_cover_a_protected_child(repository):
    record = verified_record(match_scope="domain-subtree")
    record["source_ids"].append("scope-review")
    add_verified(repository, record)
    validate_repository(repository)

    settings_path = repository / "config/settings.yml"
    settings = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
    settings["allowlist"] = [{
        "domain": "safe.sub.example.com",
        "match_scope": "exact-host",
        "rationale": "Synthetic protected service",
        "source": "Synthetic test review",
        "reviewed_at": "2026-01-02",
    }]
    settings_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    with pytest.raises(ValueError, match="conflicts with a protected hostname"):
        validate_repository(repository)


def test_automatic_publication_cannot_be_enabled(repository):
    settings_path = repository / "config/settings.yml"
    settings = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
    settings["automation"]["auto_publish"]["enabled"] = True
    settings_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    with pytest.raises(ValueError, match="auto_publish.*enabled"):
        validate_repository(repository)


@pytest.mark.parametrize(("args", "code", "output"), [
    (["--help"], 0, "normalize"),
    (["normalize", "HTTPS://Sub.Example.COM/path"], 0, "sub.example.com"),
    (["normalize", "com.ph"], 1, "public suffixes cannot be blocked"),
    (["validate"], 0, "Configuration, schemas and datasets are valid."),
])
def test_cli(tmp_path, args, code, output):
    completed = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *args],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert completed.returncode == code
    assert output in (completed.stdout if code == 0 else completed.stderr)
