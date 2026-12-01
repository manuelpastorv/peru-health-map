#!/usr/bin/env python3
"""Discover the public data routes used by INEI's interactive 2025 census tables."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

PAGE_URL = "https://censos2025.inei.gob.pe/resultados/descarga-de-datos/cuadros-estadisticos/cuadros-interactivos"
MAX_SCRIPT_BYTES = 12 * 1024 * 1024
MAX_TOTAL_BYTES = 50 * 1024 * 1024


class ScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []
        self.base_href = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "base":
            self.base_href = attrs.get("href")
        if tag.lower() == "script":
            src = attrs.get("src")
            if src:
                self.sources.append(src)
        if tag.lower() == "link" and "modulepreload" in attrs.get("rel", "").casefold():
            href = attrs.get("href")
            if href:
                self.sources.append(href)


def script_urls_from_html(html: str, page_url: str = PAGE_URL) -> list[str]:
    parser = ScriptParser()
    parser.feed(html)
    effective_base = urljoin(page_url, parser.base_href) if parser.base_href else page_url
    return list(dict.fromkeys(urljoin(effective_base, src) for src in parser.sources))


def get_bytes(url: str, max_bytes: int) -> tuple[bytes, str]:
    req = Request(url, headers={"User-Agent": "PeruHealthMap-PHA016/1.0", "Accept": "*/*"})
    with urlopen(req, timeout=60) as response:
        status = getattr(response, "status", 200)
        if status != 200:
            raise RuntimeError(f"HTTP {status} for {url}")
        content_type = response.headers.get("Content-Type", "")
        payload = response.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise RuntimeError(f"Response exceeds byte limit: {url}")
    return payload, content_type


def find_api_evidence(text: str) -> list[str]:
    patterns = (r".{0,100}(?:/api/v1|api/v1/).{0,180}", r".{0,80}(?:fetch[(]|axios[.]|baseURL|seguro|afiliación).{0,140}")
    hits = []
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE | re.DOTALL):
            snippet = re.sub(r"\s+", " ", match.group(0)).strip()
            if snippet not in hits:
                hits.append(snippet[:320])
            if len(hits) >= 40:
                return hits
    return hits


def parser_base(html: str) -> str | None:
    parser = ScriptParser()
    parser.feed(html)
    return parser.base_href


def discover(output: Path) -> dict:
    html_bytes, html_type = get_bytes(PAGE_URL, 4 * 1024 * 1024)
    html = html_bytes.decode("utf-8", errors="replace")
    scripts = script_urls_from_html(html)
    script_records = []
    hits = []
    total = 0
    for url in scripts:
        try:
            raw, content_type = get_bytes(url, MAX_SCRIPT_BYTES)
        except Exception as exc:
            script_records.append({"url": url, "error": str(exc)})
            continue
        total += len(raw)
        if total > MAX_TOTAL_BYTES:
            raise RuntimeError("Total JavaScript scan exceeded byte limit")
        digest = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8", errors="replace")
        matches = find_api_evidence(text)
        script_records.append({
            "url": url,
            "content_type": content_type,
            "bytes": len(raw),
            "sha256": digest,
            "api_evidence": len(matches),
        })
        for snippet in matches:
            hits.append({"script": url, "snippet": snippet})
    report = {
        "contract": "PHA-016",
        "publisher": "Instituto Nacional de Estadística e Informática (INEI)",
        "page_url": PAGE_URL,
        "document_base_href": parser_base(html),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "page_content_type": html_type,
        "page_sha256": hashlib.sha256(html_bytes).hexdigest(),
        "script_count": len(scripts),
        "script_files": script_records,
        "api_evidence": hits[:100],
        "decision": "endpoint-discovery-only; no census values acquired or integrated",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "page_url": PAGE_URL,
        "document_base_href": parser_base(html),
        "script_count": len(scripts),
        "script_files": script_records,
        "api_evidence": hits[:100],
    }, ensure_ascii=False))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="candidate/pha016_endpoint_discovery.json")
    args = parser.parse_args()
    discover(Path(args.output))


if __name__ == "__main__":
    main()
