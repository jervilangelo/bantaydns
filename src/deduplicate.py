"""Merge candidate observations while preserving approved decisions and evidence."""

from collections.abc import Iterable
from typing import Any

from .normalize import normalize_domain


def deduplicate(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return one record per normalized hostname/category pair.

    Pass existing records first. A verified record takes precedence over a new
    candidate, and the first record wins ties. Evidence contents live separately.
    """
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for record in records:
        domain = normalize_domain(record["domain"])
        key = (domain, record["category"])
        previous = by_key.get(key, record)
        # Candidate records cannot revive a previous rejection or retirement.
        preferred = record if (
            previous["review_status"] == "pending" and record["review_status"] == "verified"
        ) else previous
        dates = [date for date in (previous["first_seen"], record["first_seen"]) if date]
        by_key[key] = {
            **preferred,
            "domain": domain,
            "first_seen": min(dates, default=None),
            "source_ids": sorted(set(previous["source_ids"]) | set(record["source_ids"])),
        }
    return [by_key[key] for key in sorted(by_key)]
