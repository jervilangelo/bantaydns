from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil

import pytest
import yaml

from src.collect import build_review_batch
from src.review import review_decision, review_queue


ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 2)
SOURCE = "pagcor-offshore-warning"
SOURCE_URL = "https://www.pagcor.ph/headlines/example.html"


def write_batch(path, *hosts):
    payload = f"""<p class="head-banner">Illegal offshore gaming warning</p>
<p class="date-posted">SUN | 6.29.2025</p>
<p class="body-text">The sites include {'; '.join(hosts)}.</p>""".encode()
    batch = build_review_batch(ROOT, payload, SOURCE, SOURCE_URL, TODAY.isoformat())
    path.write_text(json.dumps(batch), encoding="utf-8")
    return path


def test_review_merges_batches_and_preserves_data(tmp_path):
    before = {path: sha256(path.read_bytes()).digest() for path in (ROOT / "data").rglob("*.csv")}
    first = write_batch(tmp_path / "first.json", "sub.example.com", "example.net")
    second = write_batch(tmp_path / "second.json", "sub.example.com")
    queue = review_queue(ROOT, [first, second], TODAY)
    assert queue == review_queue(ROOT, [second, first], TODAY)
    assert len(queue["candidates"]) == 2
    assert len(queue["evidence"]) == 3
    assert all(batch["count_anomaly"] for batch in queue["batches"])
    assert all(row["decision"] == "manual-review" for row in queue["candidates"])
    assert len(queue["candidates"][1]["source_ids"]) == 2

    second.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid collector batch"):
        review_queue(ROOT, [first, second], TODAY)
    assert before == {path: sha256(path.read_bytes()).digest() for path in before}


def test_allowlist_rejects_candidate_in_review_queue(tmp_path):
    for directory in ("config", "schemas", "data"):
        shutil.copytree(ROOT / directory, tmp_path / directory)
    path = tmp_path / "config/settings.yml"
    settings = yaml.safe_load(path.read_text(encoding="utf-8"))
    settings["allowlist"] = [{
        "domain": "example.com", "match_scope": "domain-subtree",
        "rationale": "Synthetic protection", "source": "test", "reviewed_at": TODAY.isoformat(),
    }]
    path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    batch = write_batch(tmp_path / "batch.json", "sub.example.com")
    result = review_queue(tmp_path, [batch], TODAY)
    assert result["candidates"][0]["decision"] == "rejected"


def test_eligibility_requires_separate_classification_and_relevance_evidence():
    publishers = ("source-a", "source-b")
    sources = {source: {
        "publisher": source, "kind": "research", "url": f"https://{source}.example.com",
        "enabled": True, "license_status": "cleared",
    } for source in publishers}
    settings = {
        "allowlist": [],
        "review": {
            "categories": {"gambling": {"minimum_publishers": 2, "trusted_source_ids": publishers}},
            "source_counts": {source: {} for source in publishers},
        },
        "automation": {"auto_publish": {"trusted_source_ids": publishers}},
    }
    record = {
        "domain": "sub.example.com", "category": "gambling", "first_seen": "2026-01-02",
        "ph_relevance": ["philippine-origin"], "regulatory_status": "unknown", "confidence": "high",
        "match_scope": "exact-host", "license_status": "cleared",
    }
    evidence = [{
        "evidence_id": source, "source_id": source, "source_url": sources[source]["url"],
        "retrieved_at": "2026-01-02", "license_status": "cleared", "evidence_type": kind,
    } for source, kind in zip(publishers, ("classification", "philippine-origin"), strict=True)]
    args = (evidence, sources, settings, TODAY, set(), set(), set())
    assert review_decision(record, *args)[0] == "auto-eligible"
    assert review_decision({**record, "domain": "tenant.github.io"}, *args)[0] == "manual-review"
    evidence[1]["evidence_type"] = "classification"
    assert review_decision(record, *args)[0] == "manual-review"
