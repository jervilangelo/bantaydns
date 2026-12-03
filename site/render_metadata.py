"""Render the public download catalog and JSON-LD from published release metadata."""

import json
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree


SITE = "https://jervilangelo.github.io/bantaydns/"
REPO = "https://github.com/jervilangelo/bantaydns"
CREATOR = "https://github.com/jervilangelo"
SOURCES = f"{REPO}/blob/main/SOURCES.md"
CATALOG = {
    "expanded-combined": ("Expanded Combined", "Pornography and gambling domains from Philippine and international sources, including maintainer submissions."),
    "philippine-combined": ("Philippine Combined", "Independently verified Philippine pornography and gambling domains."),
    "philippine-adult": ("Philippine Adult", "Independently verified pornography domains relevant to the Philippines."),
    "philippine-gambling": ("Philippine Gambling", "Independently verified online gambling domains relevant to the Philippines."),
    "global-combined": ("Global Combined", "Pornography and online gambling domains from upstream international lists."),
    "global-adult": ("Global Adult", "Pornography domains from upstream international lists."),
    "global-gambling": ("Global Gambling", "Online gambling domains from upstream international lists."),
    "global-nsfw": ("Global NSFW", "Separate NSFW subtree rules from HaGeZi, following upstream classification."),
}
FORMATS = {
    "txt": ("TXT", "text/plain"),
    "hosts": ("Hosts", "text/plain"),
    "adguard": ("AdGuard DNS", "text/plain"),
    "rpz": ("BIND RPZ", "text/plain"),
    "dnsmasq": ("dnsmasq", "text/plain"),
    "unbound": ("Unbound", "text/plain"),
    "json": ("JSON", "application/json"),
    "csv": ("CSV", "text/csv"),
    "jsonl": ("JSONL", "application/jsonl"),
}


def render(public: Path) -> None:
    index = public / "index.html"
    html = index.read_text(encoding="utf-8")
    sitemap = ElementTree.parse(public / "sitemap.xml")
    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    if (sitemap.getroot().tag != namespace + "urlset"
            or [loc.text for loc in sitemap.findall(f"{namespace}url/{namespace}loc")] != [SITE]
            or f'<link rel="canonical" href="{SITE}">' not in html):
        raise ValueError("Sitemap and canonical URL must match the project homepage")

    metadata = json.loads((public / "dataset.json").read_text(encoding="utf-8"))
    author = {"@id": f"{SITE}#creator"}
    website = {
        "@type": "WebSite", "@id": f"{SITE}#website", "url": SITE,
        "name": "BantayDNS", "inLanguage": "en", "creator": author,
    }
    graph = [website, {
        "@type": "Person", "@id": author["@id"], "name": "Jervil Angelo De Leon",
        "url": CREATOR,
    }, {
        "@type": "SoftwareSourceCode", "@id": f"{SITE}#source",
        "name": "BantayDNS", "url": SITE, "codeRepository": REPO,
        "description": "Python tools for collecting, validating, and publishing DNS blocklist datasets.",
        "programmingLanguage": "Python", "license": f"{REPO}/blob/main/LICENSE",
        "creator": author,
    }]
    catalog = ""
    if metadata:
        version = metadata["version"]
        release = f"{REPO}/releases/tag/{quote(version, safe='')}"
        modified = datetime.fromisoformat(metadata["updated_at"])
        website["about"] = []
        items = []
        for key, dataset in metadata["datasets"].items():
            name, description = CATALOG[key]
            downloads = []
            links = []
            for fmt, asset in dataset["formats"].items():
                label, mime = FORMATS[fmt]
                url = f"{REPO}/releases/download/{quote(version, safe='')}/{quote(asset['name'], safe='')}"
                if asset["url"] != url:
                    raise ValueError(f"Unexpected release URL for {asset['name']}")
                downloads.append({
                    "@type": "DataDownload", "name": f"{name} ({label})",
                    "encodingFormat": mime, "contentUrl": url,
                })
                links.append(f'<li><a href="{escape(url)}">{escape(name)} ({label})</a></li>')
            dataset_url = f"{SITE}#{key}"
            website["about"].append({"@id": dataset_url})
            graph.append({
                "@type": "Dataset", "@id": dataset_url, "url": dataset_url,
                "name": f"BantayDNS {name}", "description": description,
                "creator": author, "version": version, "dateModified": modified.isoformat(),
                "isAccessibleForFree": True, "distribution": downloads,
                "license": (f"{REPO}/blob/main/LICENSE-DATA" if key.startswith("philippine-")
                            else "https://spdx.org/licenses/GPL-3.0-only.html" if key == "global-nsfw"
                            else SOURCES),
            })
            items.append(
                f'<details id="{key}"><summary>{escape(name)}</summary>'
                f'<p>{escape(description)} {escape(dataset["license"])} '
                f'<a href="{SOURCES}">Licensing and attribution</a>.</p>'
                f'<ul>{"".join(links)}</ul></details>'
            )
        catalog = (
            '<section class="dataset-catalog" aria-labelledby="catalog-heading">'
            '<h3 id="catalog-heading">Direct dataset downloads</h3>'
            f'<p><a href="{escape(release)}">{escape(version)}</a> · '
            f'Updated <time datetime="{escape(modified.isoformat())}">{modified.date()}</time></p>'
            + "\n".join(items) + "</section>"
        )

    structured = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    replacements = {
        "<!-- search-structured-data -->": '<script type="application/ld+json">'
        + structured.replace("<", "\\u003c") + "</script>",
        "<!-- search-dataset-catalog -->": catalog,
    }
    for marker, value in replacements.items():
        if html.count(marker) != 1:
            raise ValueError(f"Expected one HTML marker for {marker}")
        html = html.replace(marker, value)
    index.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
