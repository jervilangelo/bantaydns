import pytest

from src.normalize import normalize_domain


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Example.COM", "example.com"),
        ("HTTPS://Example.COM:443/path?x=1#section", "example.com"),
        ("//Sub.Example.COM/path", "sub.example.com"),
        ("Sub.Example.COM.", "sub.example.com"),
        ("Bücher.de", "xn--bcher-kva.de"),
        ("Bücher。de。", "xn--bcher-kva.de"),
        ("tenant.github.io", "tenant.github.io"),
        ("Sub.Example.COM.PH", "sub.example.com.ph"),
    ],
)
def test_normalize(value, expected):
    assert normalize_domain(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "", "example..com", "example.com..", "-example.com", "ex_ample.com",
        "*.example.com", "example.com/path", "https://", "http://example.com:",
        "https://example.com:65536", "https://example.com:wrong", "ftp://example.com",
        "https://user:secret@example.com", "https://exa\nmple.com", "https://exa\\mple.com",
        "https://example%2ecom/", "127.0.0.1", "127.0.0.1.", "127.1",
        "http://[::1]", "https://[v1.example.com]", "0x7f.0.0.1",
        "com", "ph", "com.ph", "co.uk", "github.io", "localhost",
        "sub.localhost", "router.home.arpa", "machine.internal", "sub.invalid",
        "x" * 64 + ".com",
    ],
)
def test_reject_invalid_or_overbroad(value):
    with pytest.raises(ValueError):
        normalize_domain(value)
