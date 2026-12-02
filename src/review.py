"""Reconcile discovery batches into a local, read-only candidate review queue."""

from datetime import date
from pathlib import Path
import json
import re

from .deduplicate import deduplicate
from .normalize import uses_private_suffix
from .validate import (
    check_hostname, check_observation, check_references, check_schema, check_source_url,
    check_verified, covers, key, load_config, load_schema, read_records, validate_repository,
)


def read_batch(path: Path) -> dict:
    with path.open("rb") as stream:
        payload = stream.read(10_000_001)
    if len(payload) > 10_000_000:
        raise ValueError(f"{path}: batch exceeds 10 MB")
    batch = json.loads(payload)
    if (
        not isinstance(batch, dict)
        or batch.keys() != {"source_id", "sha256", "candidates", "evidence"}
        or not isinstance(batch["source_id"], str)
        or not isinstance(batch["sha256"], str)
        or not re.fullmatch(r"[0-9a-f]{64}", batch["sha256"])
        or not isinstance(batch["candidates"], list)
        or not isinstance(batch["evidence"], list)
    ):
        raise ValueError(f"{path}: invalid collector batch")
    return batch


def review_queue(root: Path, paths: list[Path], reviewed_at: date) -> dict:
    validate_repository(root)
    settings = load_config(root / "config/settings.yml")
    sources = load_config(root / "config/sources.yml")["sources"]
    schemas = {name: load_schema(root / "schemas" / f"{name}.schema.json")
               for name in ("candidate", "domain", "evidence")}
    datasets = settings["datasets"]
    existing = [record for record, _ in read_records(root / datasets["pending"], schemas["candidate"])]
    verified = {
        key(record)
        for relative_path in datasets["verified"].values()
        for record, _ in read_records(root / relative_path, schemas["domain"])
    }

    batches = []
    candidates = list(existing)
    existing_ids = {evidence_id for record in existing for evidence_id in record["source_ids"]}
    evidence = {
        row["evidence_id"]: row
        for field in ("pending_evidence", "evidence")
        for row, _ in read_records(root / datasets[field], schemas["evidence"])
        if row["evidence_id"] in existing_ids
    }
    held = set()
    rejected = {key(record) for record in existing if record["review_status"] == "rejected"}
    for path in paths:
        batch = read_batch(path)
        source_id = batch["source_id"]
        limits = settings["review"]["source_counts"].get(source_id)
        by_id = {}
        for row in batch["evidence"]:
            check_schema(schemas["evidence"], row, str(path))
            check_hostname(row["domain"], str(path))
            check_source_url(row["source_url"], str(path))
            if row["source_id"] != source_id or row["observed_at"] > row["retrieved_at"]:
                raise ValueError(f"{path}: inconsistent evidence source or dates")
            evidence_id = row["evidence_id"]
            if evidence_id in by_id:
                raise ValueError(f"{path}: duplicate evidence ID {evidence_id}")
            by_id[evidence_id] = row
            if previous := evidence.get(evidence_id):
                # The same snapshot can be retrieved more than once.
                retrieval = min(row["retrieved_at"], previous["retrieved_at"])
                if {**previous, "retrieved_at": retrieval} != {**row, "retrieved_at": retrieval}:
                    raise ValueError(f"{path}: conflicting evidence ID {evidence_id}")
                row = {**row, "retrieved_at": retrieval}
            evidence[evidence_id] = row
        used = set()
        candidate_keys = set()
        for record in batch["candidates"]:
            check_schema(schemas["candidate"], record, str(path))
            check_hostname(record["domain"], str(path))
            check_observation(record, str(path))
            check_references(record, by_id, str(path))
            used.update(record["source_ids"])
            candidate_keys.add(key(record))
            if record["review_status"] == "rejected":
                rejected.add(key(record))
        if by_id.keys() - used:
            raise ValueError(f"{path}: evidence has no candidate reference")
        count = len(candidate_keys)
        anomalous = count == 0 or bool(limits and not limits["min"] <= count <= limits["max"])
        if anomalous:
            held.update(candidate_keys)
        candidates.extend(batch["candidates"])
        batches.append({"source_id": source_id, "sha256": batch["sha256"],
                        "candidate_count": count, "count_anomaly": anomalous})

    classifications = {}
    conflicts = set()
    for record in candidates:
        record_key = key(record)
        claim = tuple(record[field] for field in ("subcategory", "regulatory_status", "match_scope"))
        if classifications.setdefault(record_key, claim) != claim:
            conflicts.add(record_key)
    selected = deduplicate(sorted(
        candidates, key=lambda row: (row["discovered_at"], json.dumps(row, sort_keys=True)),
    ))
    for record in selected:
        linked = [evidence[evidence_id] for evidence_id in record["source_ids"]]
        decision, reason = review_decision(record, linked, sources, settings, reviewed_at,
                                           held, rejected, verified | conflicts)
        record["decision"] = decision
        record["decision_reason"] = reason
    return {
        "reviewed_at": reviewed_at.isoformat(),
        "batches": sorted(batches, key=lambda row: (row["source_id"], row["sha256"], row["candidate_count"])),
        "candidates": selected,
        "evidence": [evidence[evidence_id] for evidence_id in sorted(evidence)],
    }


def review_decision(record, evidence, sources, settings, reviewed_at, held, rejected, verified):
    record_key = key(record)
    if record_key in rejected:
        return "rejected", "Candidate has a prior rejection."
    if any(covers(rule, record["domain"]) or covers(record, rule["domain"])
           for rule in settings["allowlist"]):
        return "rejected", "Candidate overlaps a protected hostname."
    if record_key in held:
        return "manual-review", "Source candidate count falls outside its review bounds."
    if uses_private_suffix(record["domain"]):
        return "manual-review", "Shared or privately delegated infrastructure requires review."
    if record_key in verified or record["match_scope"] != "exact-host":
        return "manual-review", "Existing verified record, conflicting claims or broader scope requires review."

    rules = settings["review"]["categories"][record["category"]]
    trusted = settings["automation"]["auto_publish"]["trusted_source_ids"]
    publishers = set()
    for row in evidence:
        source_id = row["source_id"]
        source = sources.get(source_id)
        if (not source or source_id not in trusted or source_id not in rules["trusted_source_ids"]
                or source_id not in settings["review"]["source_counts"]
                or source.get("candidate_only") or source["kind"] in {"search", "community"}
                or row["source_url"] != source["url"] or row["evidence_type"] == "discovery-lead"):
            return "manual-review", "Evidence requires manual source or classification review."
        publishers.add(source["publisher"])
    if len(publishers) < rules["minimum_publishers"] or record["confidence"] != "high":
        return "manual-review", "Independent evidence or confidence is below the eligibility threshold."
    if {"regulatory-licensed", "regulatory-unlicensed"} <= {row["evidence_type"] for row in evidence}:
        return "manual-review", "Conflicting regulatory claims require review."
    try:
        check_verified(
            {**record, "last_verified": reviewed_at.isoformat(), "review_status": "verified"},
            evidence, sources, settings["allowlist"], "eligibility check",
        )
    except ValueError as exc:
        return "manual-review", str(exc)
    return "auto-eligible", "Candidate meets configured eligibility gates and awaits the publication workflow."
