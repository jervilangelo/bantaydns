"""BantayDNS command-line entry point."""

import argparse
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
    args = parser.parse_args()

    try:
        if args.command == "normalize":
            print(normalize_domain(args.domain_or_url))
        else:
            validate_repository(Path(__file__).resolve().parent)
            print("Configuration, schemas and datasets are valid.")
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
