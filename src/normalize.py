"""Parse and validate blockable hostnames without network access."""

import ipaddress
import re
from urllib.parse import urlsplit

import idna
import tldextract


_PUBLIC_SUFFIX = tldextract.TLDExtract(
    suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True
)
_PRIVATE_SUFFIXES = {"alt", "home.arpa", "internal", "lan", "local", "localhost", "onion"}
_INVALID_INPUT = re.compile(r"[\s\x00-\x1f\x7f\\]")
_IP_COMPONENT = re.compile(r"(?:[0-9]+|0x[0-9a-f]+)")


def uses_private_suffix(domain: str) -> bool:
    """Return whether the canonical hostname sits under a PSL private boundary."""
    return _PUBLIC_SUFFIX(domain).is_private


def normalize_domain(value: str) -> str:
    """Return the ASCII hostname, retaining every label above the public suffix."""
    value = value.strip()
    if not value or _INVALID_INPUT.search(value):
        raise ValueError("expected a hostname or HTTP(S) URL without embedded whitespace")

    if "://" in value or value.startswith("//"):
        parsed = urlsplit(value)
        if parsed.scheme not in {"", "http", "https"}:
            raise ValueError("only HTTP(S) URLs are supported")
        if not parsed.hostname or "@" in parsed.netloc:
            raise ValueError("URL must have a hostname and no credentials")
        if parsed.netloc.startswith("["):
            raise ValueError("IP literals are not blockable hostnames")
        if parsed.netloc.endswith(":"):
            raise ValueError("URL port is empty")
        _ = parsed.port  # Validate the optional port before discarding it.
        value = parsed.hostname

    try:
        ipaddress.ip_address(value.removesuffix("."))
    except ValueError:
        pass
    else:
        raise ValueError("IP literals are not blockable hostnames")

    try:
        domain = idna.encode(value, uts46=True, std3_rules=True).decode("ascii")
    except idna.IDNAError as exc:
        raise ValueError(f"invalid hostname: {exc}") from exc

    domain = domain.removesuffix(".")
    if all(_IP_COMPONENT.fullmatch(label) for label in domain.split(".")):
        raise ValueError("IP literals are not blockable hostnames")
    if any(domain == suffix or domain.endswith("." + suffix) for suffix in _PRIVATE_SUFFIXES):
        raise ValueError("private or reserved hostname")
    parts = _PUBLIC_SUFFIX(domain)
    if not parts.suffix:
        raise ValueError("hostname must use a recognized public suffix")
    if not parts.domain:
        raise ValueError("public suffixes cannot be blocked")
    return domain
