# Contributing to BantayDNS

Use the [issue forms](https://github.com/jervilangelo/bantaydns/issues/new/choose) for an exact hostname, correction, source suggestion, or tooling bug. For classification changes, include dated public evidence of category and Philippine relevance, an exact source locator, and reuse terms. Keep explicit media, private information, browsing histories and credentials out of issues.

Maintainers triage suggestions in the issue thread and give correction reports priority. Review the hostname and match scope, source rights, relevant date, independent evidence, and protected infrastructure. Record accepted changes in the reviewed CSVs with supporting evidence. Preserve prior decisions in Git history. Treat licensing and other regulatory claims as dated metadata.

For code changes, use Python 3.12 and run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python main.py validate
python main.py build dataset-2000.01.01.1
```

Use synthetic fixtures. Keep bulk source snapshots and working review batches local. Contributor changes to `main` require a passing validation check and review. The repository owner retains administrative access and dispatches the release workflow from `main` after reviewing verified-data changes. A released version is immutable, so corrections use a new revision. Release notes list added and removed hostnames.
