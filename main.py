"""BantayDNS command-line entry point."""

import argparse
import json
from pathlib import Path
import sys

from src.normalize import normalize_domain
from src.validate import validate_repository


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate BantayDNS datasets and normalize hostnames.")
    commands = parser.add_subparsers(dest="command", required=True)
    normalize = commands.add_parser("normalize", help="extract and validate a hostname")
    normalize.add_argument("domain_or_url")
    commands.add_parser("validate", help="check local configuration, schemas and datasets")
    collect = commands.add_parser("collect", help="emit a manual-review batch from an enabled source")
    collect.add_argument("source_id")
    review = commands.add_parser("review", help="reconcile local batches into a manual review queue")
    review.add_argument("batches", type=Path, nargs="+")
    build = commands.add_parser("build", help="build an immutable local dataset preview")
    build.add_argument("version", help="dataset-YYYY.MM.DD.N")
    args = parser.parse_args()

    try:
        if args.command == "normalize":
            print(normalize_domain(args.domain_or_url))
        elif args.command == "validate":
            validate_repository(Path(__file__).resolve().parent)
            print("Configuration, schemas and datasets are valid.")
        elif args.command == "collect":
            from src.collect import collect_source

            print(json.dumps(collect_source(Path(__file__).resolve().parent, args.source_id), indent=2))
        elif args.command == "review":
            from datetime import datetime
            from src.collect import MANILA
            from src.review import review_queue

            queue = review_queue(Path(__file__).resolve().parent, args.batches, datetime.now(MANILA).date())
            print(json.dumps(queue, indent=2))
        else:
            from src.build import build_distribution

            print(build_distribution(Path(__file__).resolve().parent, args.version))
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
