"""Validate local data contracts and reviewed records without DNS or HTTP requests."""

import csv
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from referencing import Registry
import yaml
from yaml.constructor import ConstructorError

from .normalize import normalize_domain


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject ambiguous configuration mappings."""

    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep=deep)
        if len(mapping) != len(node.value):
            raise ConstructorError(problem="duplicate YAML mapping key", problem_mark=node.start_mark)
        return mapping


def load_config(path: Path) -> Any:
    try:
        return yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)
    except yaml.YAMLError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def load_schema(path: Path) -> Draft202012Validator:
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
    except (SchemaError, ValueError) as exc:
        raise ValueError(f"{path}: {exc.message if isinstance(exc, SchemaError) else exc}") from exc
    return Draft202012Validator(schema, format_checker=FormatChecker(), registry=Registry())


def check_schema(validator: Draft202012Validator, record: Any, location: str) -> None:
    error = next(validator.iter_errors(record), None)
    if error is not None:
        raise ValueError(f"{location} {error.json_path}: {error.message}")


def check_policy(policy: Any, domain_schema: dict) -> None:
    vocabularies = {
        entry["if"]["properties"]["category"]["const"]: entry["then"]["properties"]["subcategory"]["enum"]
        for entry in domain_schema["allOf"]
    }
    vocabularies["ph_relevance"] = domain_schema["properties"]["ph_relevance"]["items"]["enum"]
    vocabularies["review_status"] = domain_schema["properties"]["review_status"]["enum"]
    if not isinstance(policy, dict) or policy.keys() != vocabularies.keys() | {"regulatory_policy", "exclusions"}:
        raise ValueError("config/categories.yml: expected category vocabularies, regulatory policy and exclusions")
    for name, values in vocabularies.items():
        descriptions = policy[name]
        if not isinstance(descriptions, dict) or descriptions.keys() != set(values):
            raise ValueError(f"config/categories.yml: {name} vocabulary differs from domain schema")
        if not all(isinstance(value, str) and value.strip() for value in descriptions.values()):
            raise ValueError(f"config/categories.yml: {name} requires non-empty policy descriptions")
    exclusions = policy["exclusions"]
    if not isinstance(exclusions, list) or not exclusions or not all(
        isinstance(value, str) and value.strip() for value in exclusions
    ):
        raise ValueError("config/categories.yml: exclusions must be a non-empty list of descriptions")
    if not isinstance(policy["regulatory_policy"], str) or not policy["regulatory_policy"].strip():
        raise ValueError("config/categories.yml: regulatory policy description is required")


def read_records(path: Path, validator: Draft202012Validator):
    """Read canonical CSV rows. Array fields contain JSON and nullable dates use blank cells."""
    properties = validator.schema["properties"]
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        try:
            if reader.fieldnames != validator.schema["required"]:
                raise ValueError(f"{path}: CSV header does not match the schema")
            for row in reader:
                location = f"{path}:{reader.line_num}"
                if None in row or None in row.values():
                    raise ValueError(f"{location}: wrong number of CSV fields")
                for name, field in properties.items():
                    if field.get("type") == "array":
                        try:
                            row[name] = json.loads(row[name])
                        except ValueError as exc:
                            raise ValueError(f"{location}: {name} must contain a JSON array") from exc
                    elif row[name] == "" and {"type": "null"} in field.get("anyOf", []):
                        row[name] = None
                check_schema(validator, row, location)
                check_hostname(row["domain"], location)
                yield row, location
        except csv.Error as exc:
            raise ValueError(f"{path}:{reader.line_num}: malformed CSV: {exc}") from exc


def check_hostname(domain: str, location: str) -> None:
    try:
        normalized = normalize_domain(domain)
    except ValueError as exc:
        raise ValueError(f"{location}: {exc}") from exc
    if normalized != domain:
        raise ValueError(f"{location}: domain must use its canonical hostname")


def check_source_url(value: str, location: str) -> None:
    try:
        normalize_domain(value)
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("expected an absolute HTTP(S) source URL")
    except ValueError as exc:
        raise ValueError(f"{location}: invalid source URL: {exc}") from exc


def key(record: dict) -> tuple[str, str]:
    return record["domain"], record["category"]


def read_evidence(path: Path, validator: Draft202012Validator) -> dict[str, dict]:
    evidence = {}
    for row, location in read_records(path, validator):
        if row["evidence_id"] in evidence:
            raise ValueError(f"{location}: duplicate evidence ID")
        if row["retrieved_at"] < row["observed_at"]:
            raise ValueError(f"{location}: evidence retrieval precedes observation")
        check_source_url(row["source_url"], location)
        evidence[row["evidence_id"]] = row
    return evidence


def check_observation(record: dict, location: str) -> None:
    if (record["dns_status"] == "unknown") != (record["last_dns_check"] is None):
        raise ValueError(f"{location}: DNS status and DNS check date must describe the same observation")


def check_references(record: dict, evidence: dict[str, dict], location: str) -> list[dict]:
    linked = []
    for evidence_id in record["source_ids"]:
        row = evidence.get(evidence_id)
        if row is None or key(row) != key(record):
            raise ValueError(f"{location}: evidence ID {evidence_id} must refer to the same domain and category")
        linked.append(row)
    return linked


def covers(rule: dict, hostname: str) -> bool:
    domain = rule["domain"]
    return hostname == domain or (
        rule["match_scope"] == "domain-subtree" and hostname.endswith("." + domain)
    )


def check_verified(record: dict, evidence: list[dict], sources: dict, allowlist: list, location: str) -> None:
    if record["review_status"] != "verified":
        raise ValueError(f"{location}: only reviewed and verified records belong in verified datasets")
    if record["license_status"] != "cleared" or record["confidence"] == "low":
        raise ValueError(f"{location}: verification requires redistribution clearance and sufficient confidence")
    if not record["first_seen"] or not record["last_verified"] or record["first_seen"] > record["last_verified"]:
        raise ValueError(f"{location}: verification requires an ordered discovery and classification review date")
    if not record["ph_relevance"]:
        raise ValueError(f"{location}: verification requires at least one Philippine relevance type")
    if any(covers(rule, record["domain"]) or covers(record, rule["domain"]) for rule in allowlist):
        raise ValueError(f"{location}: match scope conflicts with a protected hostname")

    supported = set()
    for row in evidence:
        source = sources.get(row["source_id"])
        if not source or not source["enabled"] or source["license_status"] != "cleared":
            raise ValueError(f"{location}: evidence {row['evidence_id']} lacks a reviewed, cleared source")
        if source.get("candidate_only"):
            raise ValueError(f"{location}: evidence {row['evidence_id']} is from a candidate-only source")
        if row["license_status"] != "cleared":
            raise ValueError(f"{location}: evidence {row['evidence_id']} is not cleared for redistribution")
        if row["retrieved_at"] > record["last_verified"]:
            raise ValueError(f"{location}: evidence {row['evidence_id']} postdates classification review")
        if source["kind"] != "search":
            supported.add(row["evidence_type"])

    required = {"classification", *record["ph_relevance"]}
    if record["regulatory_status"] in {"licensed", "unlicensed"}:
        required.add("regulatory-" + record["regulatory_status"])
    if record["match_scope"] == "domain-subtree":
        required.add("scope-review")
    if missing := required - supported:
        raise ValueError(f"{location}: missing qualifying evidence for {', '.join(sorted(missing))}")


def dataset_path(root: Path, value: str, directory: str) -> Path:
    path = (root / value).resolve()
    parent = (root / directory).resolve()
    if not parent.is_relative_to(root) or path.parent != parent or path.suffix != ".csv":
        raise ValueError(f"config/settings.yml: {value} must name a CSV file in {directory}")
    return path


def validate_repository(root: Path) -> tuple[dict, list[dict], dict[str, dict]]:
    """Return validated sources, verified records and evidence, or raise a contextual error."""
    root = root.resolve()
    schemas = {
        name: load_schema(root / "schemas" / f"{name}.schema.json")
        for name in ("candidate", "domain", "evidence", "manifest", "metadata", "settings", "sources")
    }
    settings = load_config(root / "config/settings.yml")
    check_schema(schemas["settings"], settings, "config/settings.yml")
    source_config = load_config(root / "config/sources.yml")
    check_schema(schemas["sources"], source_config, "config/sources.yml")
    sources = source_config["sources"]
    for source_id, source in sources.items():
        check_source_url(source["url"], f"config/sources.yml: {source_id}")
    for source_id in settings["automation"]["auto_publish"]["trusted_source_ids"]:
        source = sources.get(source_id)
        if not source or not source["enabled"] or source["license_status"] != "cleared":
            raise ValueError(f"config/settings.yml: trusted source {source_id} must be reviewed and cleared")
        if source.get("candidate_only") or source["kind"] in {"search", "community"}:
            raise ValueError(f"config/settings.yml: {source_id} requires manual review")
    trusted_ids = set(settings["automation"]["auto_publish"]["trusted_source_ids"])
    bounds = settings["review"]["source_counts"]
    for source_id, limits in bounds.items():
        if source_id not in sources or limits["min"] > limits["max"]:
            raise ValueError(f"config/settings.yml: invalid review bounds for {source_id}")
    for category, rules in settings["review"]["categories"].items():
        if set(rules["trusted_source_ids"]) - (trusted_ids & bounds.keys()):
            raise ValueError(f"config/settings.yml: {category} review rules require trusted sources with count bounds")
    check_policy(load_config(root / "config/categories.yml"), schemas["domain"].schema)
    for rule in settings["allowlist"]:
        check_hostname(rule["domain"], "config/settings.yml: allowlist")

    datasets = settings["datasets"]
    pending_path = dataset_path(root, datasets["pending"], "data/pending")
    pending_evidence_path = dataset_path(root, datasets["pending_evidence"], "data/pending")
    verified_paths = {
        category: dataset_path(root, path, "data/verified")
        for category, path in datasets["verified"].items()
    }
    evidence_path = dataset_path(root, datasets["evidence"], "data/verified")
    paths = [pending_path, pending_evidence_path, evidence_path, *verified_paths.values()]
    if len(set(paths)) != len(paths):
        raise ValueError("config/settings.yml: dataset paths must be distinct")

    verified_evidence = read_evidence(evidence_path, schemas["evidence"])
    pending_evidence = read_evidence(pending_evidence_path, schemas["evidence"])
    if verified_evidence.keys() & pending_evidence.keys():
        raise ValueError("evidence IDs must be unique across pending and verified evidence files")

    candidate_evidence = pending_evidence | verified_evidence
    pending_keys = set()
    used_candidate_evidence = set()
    for record, location in read_records(pending_path, schemas["candidate"]):
        if key(record) in pending_keys:
            raise ValueError(f"{location}: duplicate candidate domain/category")
        pending_keys.add(key(record))
        check_observation(record, location)
        check_references(record, candidate_evidence, location)
        used_candidate_evidence.update(record["source_ids"])

    used_verified_evidence = set()
    verified_records = []
    for category, path in verified_paths.items():
        verified_keys = set()
        for record, location in read_records(path, schemas["domain"]):
            if record["category"] != category or key(record) in verified_keys:
                raise ValueError(f"{location}: duplicate or wrong-category verified record")
            verified_keys.add(key(record))
            check_observation(record, location)
            linked = check_references(record, verified_evidence, location)
            check_verified(record, linked, sources, settings["allowlist"], location)
            used_verified_evidence.update(record["source_ids"])
            verified_records.append(record)

    if verified_evidence.keys() - used_verified_evidence:
        raise ValueError(f"{evidence_path}: evidence has no verified record reference")
    if pending_evidence.keys() - used_candidate_evidence:
        raise ValueError(f"{pending_evidence_path}: evidence has no candidate record reference")
    return sources, verified_records, verified_evidence
