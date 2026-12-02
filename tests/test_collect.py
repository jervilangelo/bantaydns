import hashlib
from pathlib import Path
from urllib.error import HTTPError

import pytest

from src import collect
from src.collect import build_review_batch, collect_source
from src.collectors.pagcor import parse_warning, registry_rows


ROOT = Path(__file__).resolve().parents[1]
WARNING_URL = "https://www.pagcor.ph/headlines/example.html"
WARNING = b"""
<p class="head-banner">Warning against illegal offshore gaming sites</p>
<p class="date-posted">SUN | 6.29.2025</p>
<p class="body-text">The sites include <strong>SUB.Example.COM</strong>;
 Other Brand (https://sub.example.com/path), example.org; http://user@example.net.</p>
<p class="body-text">Report issues on help.example.net.</p>
"""


def test_warning_batch_preserves_duplicate_citations_and_stays_pending():
    batch = build_review_batch(ROOT, WARNING, "pagcor-offshore-warning", WARNING_URL, "2026-12-02")
    assert batch["sha256"] == hashlib.sha256(WARNING).hexdigest()
    assert [row["domain"] for row in batch["candidates"]] == ["example.org", "sub.example.com"]
    assert len(batch["evidence"]) == 3
    assert len(batch["candidates"][1]["source_ids"]) == 2
    for row in batch["candidates"]:
        assert row["match_scope"] == "exact-host"
        assert row["review_status"] == "pending"
        assert row["regulatory_status"] == "unknown"
        assert row["ph_relevance"] == []
    assert all(row["observed_at"] == "2025-06-29" for row in batch["evidence"])
    assert batch == build_review_batch(ROOT, WARNING, "pagcor-offshore-warning", WARNING_URL, "2026-12-02")


def test_unrecognized_warning_layout_is_rejected():
    with pytest.raises(ValueError, match="unexpected PAGCOR offshore warning layout"):
        parse_warning(WARNING.replace(b"The sites include", b"Unrelated hosts"))


def test_registry_extracts_only_designated_columns_and_preserves_subdomains():
    header = ["NO.", "ADMINISTRATOR", "GAME OFFERING", "MAIN BRAND", "ROOT WORD",
              "SUB BRAND", "MAIN DOMAIN", "SUB-DOMAIN", "ADDITIONAL URL"]
    row = ["1", "support.example.org", "Casino", "Brand", None, None, "Example.COM",
           "play.example.com\nwww.example.com", "https://example.net/offer; com.ph"]
    assert registry_rows([header, row], 1, "GAME OFFERING") == [
        ("example.com", "page 1, table row 1, main domain"),
        ("play.example.com", "page 1, table row 1, sub-domain"),
        ("www.example.com", "page 1, table row 1, sub-domain"),
        ("example.net", "page 1, table row 1, additional url"),
    ]
    with pytest.raises(ValueError, match="unexpected PAGCOR hostname columns"):
        registry_rows([header[:-1], row[:-1]], 1, "GAME OFFERING")


def test_disabled_source_is_rejected_without_fetch():
    with pytest.raises(ValueError, match="not enabled"):
        collect_source(ROOT, "citizenlab-ph")


@pytest.mark.parametrize(("status", "attempts"), [(503, 3), (403, 1)])
def test_fetch_retries_only_transient_http_statuses(monkeypatch, status, attempts):
    calls = []

    def fail(opener, request, content_type):
        calls.append(request.full_url)
        raise HTTPError(request.full_url, status, "fixture error", {}, None)

    monkeypatch.setattr(collect, "read_source", fail)
    monkeypatch.setattr(collect, "sleep", lambda _: None)
    with pytest.raises(HTTPError):
        collect.fetch_source(WARNING_URL, "text/html")
    assert calls == [WARNING_URL] * attempts
