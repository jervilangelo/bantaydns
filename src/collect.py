"""Produce a manual-review batch without changing canonical datasets."""

from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .collectors.pagcor import parse_registry, parse_warning
from .deduplicate import deduplicate
from .validate import check_schema, load_config, load_schema


PAGCOR_SOURCES = ("pagcor-gsa", "pagcor-casinos", "pagcor-offshore-warning")
MAX_BYTES = 5_000_000
MANILA = timezone(timedelta(hours=8))


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_source(url: str, content_type: str) -> bytes:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "www.pagcor.ph":
        raise ValueError("collector requires an HTTPS endpoint on www.pagcor.ph")
    request = Request(url, headers={"User-Agent": "BantayDNS source review"})
    opener = build_opener(NoRedirects())
    for attempt in range(3):
        try:
            return read_source(opener, request, content_type)
        except HTTPError as exc:
            if exc.code not in {408, 429, 500, 502, 503, 504} or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def read_source(opener, request: Request, content_type: str) -> bytes:
    with opener.open(request, timeout=15) as response:
        if response.headers.get_content_type() != content_type:
            raise ValueError(f"unexpected source content type; expected {content_type}")
        payload = response.read(MAX_BYTES + 1)
    if not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("source response is empty or exceeds the size limit")
    return payload


def build_review_batch(root: Path, payload: bytes, source_id: str, source_url: str,
                       retrieved_at: str) -> dict:
    if source_id == "pagcor-offshore-warning":
        observed, leads = parse_warning(payload)
        claim = "PAGCOR named this hostname in its dated offshore gambling warning."
    elif source_id in PAGCOR_SOURCES:
        observed, leads = parse_registry(payload, source_id)
        claim = "PAGCOR listed this hostname in its dated authorized gaming registry."
    else:
        raise ValueError(f"unsupported collector source: {source_id}")

    if observed > date.fromisoformat(retrieved_at):
        raise ValueError("source edition postdates retrieval")

    candidates = []
    evidence = []
    digest = sha256(payload).hexdigest()
    for domain, locator in sorted(set(leads)):
        fingerprint = sha256(f"{digest}:{locator}:{domain}".encode()).hexdigest()
        evidence_id = f"{source_id}-{fingerprint}"
        evidence.append({
            "evidence_id": evidence_id,
            "domain": domain,
            "category": "gambling",
            "source_id": source_id,
            "source_url": source_url,
            "source_record_locator": locator,
            "observed_at": observed.isoformat(),
            "retrieved_at": retrieved_at,
            "evidence_type": "discovery-lead",
            "claim": claim,
            "license_status": "cleared",
            "review_note": None,
        })
        candidates.append({
            "domain": domain,
            "category": "gambling",
            "subcategory": "other-online-gambling",
            "country": "PH",
            "ph_relevance": [],
            "source_ids": [evidence_id],
            "regulatory_status": "unknown",
            "confidence": "low",
            "first_seen": retrieved_at,
            "last_verified": None,
            "last_dns_check": None,
            "dns_status": "unknown",
            "review_status": "pending",
            "license_status": "pending",
            "match_scope": "exact-host",
            "review_reason": "Review current classification, Philippine relevance and exact hostname.",
            "discovered_at": retrieved_at,
            "validation_results": ["hostname normalized"],
            "requested_action": "manual-review",
        })

    candidates = deduplicate(candidates)
    for name, records in (("candidate", candidates), ("evidence", evidence)):
        validator = load_schema(root / "schemas" / f"{name}.schema.json")
        for record in records:
            check_schema(validator, record, source_id)
    return {"source_id": source_id, "sha256": digest, "candidates": candidates, "evidence": evidence}


def collect_source(root: Path, source_id: str) -> dict:
    registry = load_config(root / "config/sources.yml")
    check_schema(load_schema(root / "schemas/sources.schema.json"), registry, "config/sources.yml")
    source = registry["sources"].get(source_id)
    if source_id not in PAGCOR_SOURCES or not source or not source["enabled"]:
        raise ValueError(f"collector source {source_id} is not enabled")
    if source["license_status"] != "cleared" or not source.get("candidate_only"):
        raise ValueError(f"collector source {source_id} requires clearance for candidate-only use")

    content_type = "text/html" if source_id == "pagcor-offshore-warning" else "application/pdf"
    payload = fetch_source(source["url"], content_type)
    retrieved_at = datetime.now(MANILA).date().isoformat()
    return build_review_batch(root, payload, source_id, source["url"], retrieved_at)
