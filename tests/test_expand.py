import json
from pathlib import Path
from zipfile import ZipFile

from src import expand


def test_parsing_preserves_scope_and_rejects_hosts_noise():
    rows, counts = expand.parse(
        b"# header\n0.0.0.0 Example.com sub.example.com\n0.0.0.0 example.com\n"
        b"1.1.1.1 example.org\n0.0.0.0 com.ph\n",
        "hosts",
    )
    assert rows == {"example.com": False, "sub.example.com": False}
    assert counts == {"invalid": 2, "duplicates": 1}
    assert expand.parse(b"*.example.com\nsub.example.com\n", "subtree")[0] == {
        "example.com": True, "sub.example.com": True,
    }
    rows, counts = expand.parse(b"*.example.com\nhttp://example.net/path\nsub.example.com\n", "domain")
    assert rows == {"sub.example.com": False}
    assert counts["invalid"] == 2


def test_protection_covers_parent_rules_and_shared_services():
    protected = [{"domain": "safe.example.com", "match_scope": "exact-host"}]
    assert not expand.allowed("example.com", True, protected)
    assert expand.allowed("example.com", False, protected)
    assert not expand.allowed("tenant.github.io", False, [])
    assert not expand.allowed("university.edu.ph", False, [])
    assert not expand.allowed("uos.ac.uk", False, [])


def test_failed_source_uses_last_known_good_state(tmp_path, monkeypatch):
    policy = {
        "category": "adult", "format": "hosts", "minimum": 1, "maximum": 2,
        "license": "MIT", "url": "https://blocklistproject.github.io/Lists/porn.txt",
    }
    previous = tmp_path / "state.zip"
    with ZipFile(previous, "w") as archive:
        archive.writestr("sources.json", json.dumps({"example": {"policy": policy, "checksum": "original"}}))
        archive.writestr("example.json", '{"example.com":false}')
    def unavailable(_):
        raise OSError("offline")
    monkeypatch.setattr(expand, "download", unavailable)
    rows, health, _ = expand.snapshots({"sources": {"example": policy}}, previous)
    assert rows == {"example": {"example.com": False}}
    assert health["example"]["status"] == "cached"
    assert health["example"]["checksum"] == "original"


def test_subtree_pack_omits_unsupported_formats(tmp_path):
    dataset = expand.publish_files(tmp_path, "global-nsfw", {"example.com": (True, {"source"})},
                                   "dataset-2026.12.02.6", "GPL-3.0")
    assert not {"hosts", "txt", "json"} & dataset["formats"].keys()
    assert (tmp_path / "global-nsfw.adguard.txt").read_text().splitlines() == ["||example.com^"]
    assert dataset["formats"]["adguard"]["count"] == 1


def test_unchanged_effective_snapshot_skips_packaging(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    def source_snapshot(*_):
        return (
            {"blocklist-project-adult": {"example.com": False}},
            {"blocklist-project-adult": {"status": "fresh"}},
            {},
        )
    def package(*_):
        return tmp_path
    monkeypatch.setattr(expand, "snapshots", source_snapshot)
    monkeypatch.setattr(expand, "package_release", package)
    first = "dataset-2026.12.02.6"
    path, metadata = expand.synchronize(root, first, None, None)
    assert path == tmp_path
    second = "dataset-2026.12.02.7"
    path, unchanged = expand.synchronize(root, second, tmp_path / "upstream-state.zip",
                                         tmp_path / "website.json")
    assert path is None
    assert unchanged["fingerprint"] == metadata["fingerprint"]
    assert unchanged["statistics"]["added"] == unchanged["statistics"]["removed"] == 0
