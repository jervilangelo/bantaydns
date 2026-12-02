"""Package a verified dataset for a GitHub release."""

import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from .build import build_distribution


def package_release(root: Path, version: str) -> Path:
    snapshot = build_distribution(root, version)
    target = root / "dist/release" / version
    target.mkdir(parents=True, exist_ok=True)
    archive = target / f"{version}.zip"
    with ZipFile(archive, "w") as output:
        for path in sorted(snapshot.rglob("*"), key=lambda item: item.relative_to(snapshot).as_posix()):
            if path.is_file():
                entry = ZipInfo(path.relative_to(snapshot).as_posix(), (1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                output.writestr(entry, path.read_bytes(), compress_type=ZIP_STORED)
    (target / "archive.sha256").write_bytes(
        f"{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n".encode("ascii")
    )
    for name, path in {
        "adult.txt": "domains/adult.txt",
        "gambling.txt": "domains/gambling.txt",
        "combined.txt": "domains/combined.txt",
        "hosts.txt": "hosts/combined.txt",
        "adguard.txt": "adblock/combined.txt",
        "manifest.json": "manifest.json",
    }.items():
        (target / name).write_bytes((snapshot / path).read_bytes())
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    args = parser.parse_args()
    print(package_release(Path(__file__).resolve().parents[1], args.version))
