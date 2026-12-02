"""Produce aggregate maintenance reports from audited inputs."""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json
import socket
import sys
from tempfile import TemporaryDirectory

from .collect import PAGCOR_SOURCES, collect_source
from .normalize import normalize_domain
from .review import review_queue
from .validate import validate_repository


def collection_report(root: Path, today: date) -> dict:
    failures = {}
    with TemporaryDirectory() as scratch:
        paths = []
        for source_id in PAGCOR_SOURCES:
            try:
                batch = collect_source(root, source_id)
            except (OSError, ValueError) as exc:
                # Public Actions logs receive aggregates and error types only.
                failures[source_id] = type(exc).__name__
            else:
                path = Path(scratch) / f"{source_id}.json"
                path.write_text(json.dumps(batch), encoding="utf-8")
                paths.append(path)
        queue = review_queue(root, paths, today)
        return {
            "batches": queue["batches"], "failures": failures,
            "decisions": dict(Counter(row["decision"] for row in queue["candidates"])),
        }


def audit(root: Path, today: date) -> dict:
    sources, records, _ = validate_repository(root)
    counts = Counter()
    for hostname in sorted({row["domain"] for row in records}):
        try:
            socket.getaddrinfo(hostname + ".", None)
        except socket.gaierror as exc:
            status = "nxdomain-or-no-data" if exc.errno == socket.EAI_NONAME else "resolution-error"
        else:
            status = "resolving"
        counts[status] += 1
    return {
        "dns_observations": dict(counts),
        "domains_due_for_review": sum(
            date.fromisoformat(row["last_verified"]) < today - timedelta(days=90) for row in records
        ),
        "active_sources_due_for_review": sum(
            source["enabled"] and date.fromisoformat(source["reviewed_at"]) < today - timedelta(days=90)
            for source in sources.values()
        ),
    }


def compare(root: Path, path: Path) -> dict:
    _, records, _ = validate_repository(root)
    current = {row["domain"] for row in records}
    external = set()
    skipped = 0
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            value = line.partition("#")[0].strip()
            if value and not value.startswith("!"):
                try:
                    external.add(normalize_domain(value))
                except ValueError:
                    skipped += 1
    return {
        "local_hostnames": len(current),
        "comparison_hostnames": len(external),
        "exact_hostname_overlap": len(external & current),
        "local_only_count": len(current - external),
        "invalid_rows_skipped": skipped,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("collect")
    commands.add_parser("audit")
    commands.add_parser("compare").add_argument("path", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    today = datetime.now(timezone(timedelta(hours=8))).date()
    if args.command == "collect":
        result = collection_report(root, today)
    elif args.command == "audit":
        result = audit(root, today)
    else:
        result = compare(root, args.path)
    print(json.dumps(result, indent=2, sort_keys=True))
    if result.get("failures") or any(batch["count_anomaly"] for batch in result.get("batches", [])):
        sys.exit(1)
