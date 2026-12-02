"""Keep third-party list notices with the distribution."""

from pathlib import Path

MIT_PERMISSION = """Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
"""


def write_notices(root: Path, target: Path, config: dict, notices: dict[str, bytes]) -> None:
    output = [
        "BantayDNS dataset attribution",
        "",
        "Original dataset contributions use CC0 1.0 Universal.",
        "The international packs retain their upstream terms.",
        "Global NSFW is a separate modified GPL-3.0 dataset.",
        "Changes include hostname normalization, protective exclusions, deduplication and format conversion.",
        "The normalized editable source is in upstream-state.zip. Conversion code is in the matching repository tag.",
        "",
    ]
    for rule in config["sources"].values():
        output.append(f"{rule['publisher']} — {rule['license']} — {rule['url']}")
    output.extend(("", "Block List Project adult hosts file declares MIT and identifies The Block List Project.", "",
                   MIT_PERMISSION))
    (target / "expanded-attribution.txt").write_text("\n".join(output), encoding="utf-8", newline="\n")
    for key, notice in notices.items():
        (target / f"license-{key}.txt").write_bytes(notice)
    (target / "license-bantaydns-data.txt").write_bytes((root / "LICENSE-DATA").read_bytes())
