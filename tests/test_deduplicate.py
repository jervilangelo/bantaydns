from src.deduplicate import deduplicate


def test_normalized_domain_category_key_preserves_verified_scope_and_all_evidence():
    verified = {
        "domain": "sub.example.com", "category": "gambling", "review_status": "verified",
        "match_scope": "exact-host", "source_ids": ["original"], "first_seen": "2026-02-02",
    }
    candidate = {
        **verified, "domain": "HTTPS://Sub.Example.COM/path", "review_status": "pending",
        "match_scope": "domain-subtree", "source_ids": ["new", "original"], "first_seen": "2026-01-01",
    }
    adult = {**candidate, "category": "adult", "source_ids": ["adult-source"]}
    parent = {**candidate, "domain": "example.com", "source_ids": ["parent-source"]}

    result = deduplicate([verified, parent, candidate, adult])

    assert [(r["domain"], r["category"]) for r in result] == [
        ("example.com", "gambling"), ("sub.example.com", "adult"), ("sub.example.com", "gambling"),
    ]
    assert result[-1] == {**verified, "source_ids": ["new", "original"], "first_seen": "2026-01-01"}
    assert verified["source_ids"] == ["original"]
    assert deduplicate([*result, candidate]) == result
    assert deduplicate([candidate, verified]) == [result[-1]]
