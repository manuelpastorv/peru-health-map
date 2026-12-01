#!/usr/bin/env python3
"""Bounded metadata-only DescribeCoverage audit for PHA-029."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://data.malariaatlas.org/geoserver/Accessibility/ows"
MAX_BYTES = 10 * 1024 * 1024
TIMEOUT = 90
MAX_ATTEMPTS = 2
OUT = Path("candidate")
COVERAGES = [
    {
        "mode": "walking_only",
        "id": "Accessibility__202001_Global_Walking_Only_Travel_Time_To_Healthcare",
    },
    {
        "mode": "motorized",
        "id": "Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare",
    },
]


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def text(node: ET.Element | None) -> str:
    return " ".join(" ".join(node.itertext()).split()) if node is not None else ""


def nodes(root: ET.Element, names: set[str]) -> list[ET.Element]:
    return [node for node in root.iter() if local_name(node.tag) in names]


def exception_reason(payload: bytes) -> str | None:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        return None
    for node in root.iter():
        if local_name(node.tag).casefold() in {
            "exceptionreport", "exception", "serviceexception", "serviceexceptionreport"
        }:
            return text(node)[:2000] or "OGC exception document"
    return None


def bounded_request(params: list[tuple[str, str]]) -> dict:
    url = BASE + "?" + urllib.parse.urlencode(params)
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        req = urllib.request.Request(
            url, headers={"User-Agent": "PeruHealthMap-PHA-029/1.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                payload = response.read(MAX_BYTES + 1)
                status = response.status
                content_type = response.headers.get("Content-Type", "")
            if len(payload) > MAX_BYTES:
                raise ValueError(f"response exceeded {MAX_BYTES} byte cap")
            if not 200 <= status < 300:
                raise ValueError(f"HTTP {status}")
            reason = exception_reason(payload)
            if reason:
                raise ValueError(f"OGC exception: {reason}")
            root = ET.fromstring(payload)
            return {
                "url": url,
                "attempts": attempt,
                "http_status": status,
                "content_type": content_type,
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
                "payload": payload,
                "root_local_name": local_name(root.tag),
                "root_namespace": root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else "",
                "version": root.attrib.get("version") or root.attrib.get("Version") or "",
                "root": root,
            }
        except (urllib.error.URLError, TimeoutError, ValueError, ET.ParseError) as exc:
            last_error = str(exc)
            if attempt < MAX_ATTEMPTS:
                time.sleep(attempt)
    raise RuntimeError(f"request failed after {MAX_ATTEMPTS} attempts: {last_error}")


def inventory(root: ET.Element) -> list[dict[str, str]]:
    out = []
    for node in root.iter():
        if local_name(node.tag) != "CoverageSummary":
            continue
        item = {}
        for child in node.iter():
            key = local_name(child.tag).casefold()
            if key in {"coverageid", "identifier"} and "id" not in item:
                item["id"] = text(child)
            elif key == "title" and "title" not in item:
                item["title"] = text(child)
            elif key in {"abstract", "description"} and "abstract" not in item:
                item["abstract"] = text(child)
        out.append(item)
    return out


def element_attrs(root: ET.Element, names: set[str]) -> list[dict]:
    result = []
    for node in nodes(root, names):
        result.append({
            "element": local_name(node.tag),
            "attributes": {local_name(k): v for k, v in node.attrib.items()},
            "text": text(node)[:4000],
        })
    return result


def summarize_description(root: ET.Element, expected_id: str) -> dict:
    ids = [text(node) for node in nodes(root, {"CoverageId", "Identifier"}) if text(node)]
    titles = [text(node) for node in nodes(root, {"Title"}) if text(node)]
    abstracts = [text(node) for node in nodes(root, {"Abstract", "Description"}) if text(node)]
    envelopes = []
    for node in nodes(root, {"Envelope", "EnvelopeWithTimePeriod"}):
        envelopes.append({
            "crs": node.attrib.get("srsName") or node.attrib.get("crs"),
            "axis_labels": node.attrib.get("axisLabels") or node.attrib.get("axislabels"),
            "uom_labels": node.attrib.get("uomLabels") or node.attrib.get("uomlabels"),
            "lower_corner": next((text(c) for c in node if local_name(c.tag) == "lowerCorner"), ""),
            "upper_corner": next((text(c) for c in node if local_name(c.tag) == "upperCorner"), ""),
            "begin_position": next((text(c) for c in node if local_name(c.tag) == "beginPosition"), ""),
            "end_position": next((text(c) for c in node if local_name(c.tag) == "endPosition"), ""),
        })
    grids = []
    for node in nodes(root, {"Grid", "RectifiedGrid"}):
        grids.append({
            "attributes": {local_name(k): v for k, v in node.attrib.items()},
            "low": next((text(c) for c in node.iter() if local_name(c.tag) == "low"), ""),
            "high": next((text(c) for c in node.iter() if local_name(c.tag) == "high"), ""),
            "origin": [text(c) for c in node.iter() if local_name(c.tag) == "pos"],
            "offset_vectors": [text(c) for c in node.iter() if local_name(c.tag) == "offsetVector"],
        })
    range_fields = []
    for field in (node for node in root.iter() if local_name(node.tag).casefold() == "field"):
        quantities = nodes(field, {"Quantity", "Category", "Count", "Text"})
        nil_values = nodes(field, {"NilValue"})
        range_fields.append({
            "name": field.attrib.get("name") or field.attrib.get("id") or "",
            "definition": [
                {
                    "kind": local_name(q.tag),
                    "attributes": {local_name(k): v for k, v in q.attrib.items()},
                    "text": text(q)[:1500],
                }
                for q in quantities
            ],
            "nil_values": [
                {
                    "attributes": {local_name(k): v for k, v in n.attrib.items()},
                    "text": text(n)[:500],
                }
                for n in nil_values
            ],
            "data_types": [
                {"element": local_name(n.tag), "attributes": {local_name(k): v for k, v in n.attrib.items()}, "text": text(n)}
                for n in nodes(field, {"DataType", "uom"})
            ],
        })
    metadata_links = []
    for node in nodes(root, {"Metadata", "OnlineResource", "link"}):
        attrs = {local_name(k): v for k, v in node.attrib.items()}
        if attrs or text(node):
            metadata_links.append({"element": local_name(node.tag), "attributes": attrs, "text": text(node)[:2000]})
    full_text = " ".join(text(root).split())
    license_mentions = sorted(set(re.findall(
        r"(?:CC\s*BY(?:-SA)?\s*[0-9.]?|Creative Commons[^.;,]{0,100}|licen[cs]e[^.;,]{0,100})",
        full_text, flags=re.I,
    )))
    return {
        "returned_coverage_ids": ids,
        "expected_id_match": expected_id in ids,
        "titles": titles[:10],
        "abstracts": abstracts[:10],
        "envelopes": envelopes,
        "grids": grids,
        "range_fields": range_fields,
        "temporal_elements": element_attrs(root, {"TimePeriod", "TimeInstant", "beginPosition", "endPosition", "timePosition"}),
        "metadata_links": metadata_links,
        "license_mentions_in_exact_response": license_mentions,
        "license_status": "explicit mention found; exact terms require linked-source review" if license_mentions else "not stated in this response",
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    capabilities = bounded_request([
        ("service", "WCS"), ("version", "2.0.1"), ("request", "GetCapabilities")
    ])
    if capabilities["root_local_name"].casefold() != "capabilities":
        raise RuntimeError(f"unexpected GetCapabilities root: {capabilities['root_local_name']}")
    catalog = inventory(capabilities["root"])
    available = {item.get("id") for item in catalog}
    missing = [c["id"] for c in COVERAGES if c["id"] not in available]
    if missing:
        raise RuntimeError(f"fresh service inventory does not contain exact candidate IDs: {missing}")
    formats = sorted({
        text(node) for node in nodes(capabilities["root"], {"formatSupported", "format"})
        if text(node)
    })
    (OUT / "pha029_getcapabilities.xml").write_bytes(capabilities["payload"])
    outputs = []
    for coverage in COVERAGES:
        result = bounded_request([
            ("service", "WCS"), ("version", "2.0.1"),
            ("request", "DescribeCoverage"), ("coverageId", coverage["id"]),
        ])
        if result["root_local_name"].casefold() not in {"coveragedescription", "coveragedescriptions"}:
            raise RuntimeError(f"unexpected DescribeCoverage root for {coverage['id']}: {result['root_local_name']}")
        summary = summarize_description(result["root"], coverage["id"])
        if not summary["expected_id_match"]:
            raise RuntimeError(f"service returned wrong CoverageId for {coverage['id']}: {summary['returned_coverage_ids']}")
        safe_mode = coverage["mode"]
        raw_path = OUT / f"pha029_describe_{safe_mode}.xml"
        raw_path.write_bytes(result["payload"])
        outputs.append({
            "mode": coverage["mode"],
            "expected_coverage_id": coverage["id"],
            "http_status": result["http_status"],
            "content_type": result["content_type"],
            "bytes": result["bytes"],
            "sha256": result["sha256"],
            "attempts": result["attempts"],
            "root_local_name": result["root_local_name"],
            "root_namespace": result["root_namespace"],
            "version": result["version"],
            "raw_xml_artifact": str(raw_path),
            "metadata": summary,
        })
    report = {
        "contract": "PHA-029",
        "status": "metadata-captured-needs-method-and-terms-review",
        "probe_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "service": BASE,
        "protocol": "WCS 2.0.1",
        "limits": {"max_attempts_per_request": MAX_ATTEMPTS, "timeout_seconds": TIMEOUT, "max_response_bytes": MAX_BYTES},
        "capabilities": {
            "http_status": capabilities["http_status"],
            "content_type": capabilities["content_type"],
            "bytes": capabilities["bytes"],
            "sha256": capabilities["sha256"],
            "attempts": capabilities["attempts"],
            "coverage_count": len(catalog),
            "exact_candidate_ids_present": True,
            "supported_formats": formats,
            "geotiff_explicitly_listed": any("tif" in f.casefold() for f in formats),
            "raw_xml_artifact": "candidate/pha029_getcapabilities.xml",
        },
        "coverages": outputs,
        "interpretation": {
            "nominal_year": "unverified unless explicit DescribeCoverage metadata establishes it; the ID token 202001 is not a year",
            "units": "unverified unless exact coverage range metadata or linked authoritative documentation defines units",
            "license": "unverified unless exact coverage terms are present or a linked authoritative source establishes them",
            "population_average": "not calculated; no population weighting asserted",
            "raster_requested": False,
        },
    }
    report_path = OUT / "pha029_describe_coverage.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
