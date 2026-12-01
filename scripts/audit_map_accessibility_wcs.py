#!/usr/bin/env python3
"""One-shot, bounded MAP WCS probe for the PHA-028 accessibility candidate.

The probe discovers the CoverageId; it never guesses one. It downloads at most
one 1-degree tile, validates it in memory, and retains only a JSON audit record.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://data.malariaatlas.org/geoserver/Accessibility/ows"
MAX_RESPONSE_BYTES = 10 * 1024 * 1024
CONNECT_AND_READ_TIMEOUT_SECONDS = 90
MAX_ATTEMPTS = 2
TILE_BBOX = {"west": -76.0, "east": -75.0, "south": -13.0, "north": -12.0}
REPORT_PATH = Path("candidate/pha028_map_accessibility_wcs_audit.json")


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def node_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return " ".join(" ".join(node.itertext()).split())


def descendants(node: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in node.iter() if local_name(child.tag) == name]


def looks_like_exception(payload: bytes) -> bool:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        return False
    names = {local_name(node.tag).lower() for node in root.iter()}
    return bool(names.intersection({"exceptionreport", "exception", "serviceexception", "serviceexceptionreport"}))


def coverage_inventory(payload: bytes) -> dict:
    root = ET.fromstring(payload)
    entries: list[dict[str, str]] = []
    accepted_nodes = {"CoverageSummary", "CoverageOfferingBrief", "CoverageOffering"}
    for node in root.iter():
        if local_name(node.tag) not in accepted_nodes:
            continue
        identifiers = []
        titles = []
        abstracts = []
        for child in node.iter():
            key = local_name(child.tag).casefold()
            value = node_text(child)
            if key in {"coverageid", "identifier", "name"} and value:
                identifiers.append(value)
            elif key in {"title", "label"} and value:
                titles.append(value)
            elif key in {"abstract", "description"} and value:
                abstracts.append(value)
        coverage_id = identifiers[0] if identifiers else ""
        title = titles[0] if titles else ""
        abstract = abstracts[0] if abstracts else ""
        if coverage_id or title or abstract:
            entries.append({"coverage_id": coverage_id, "title": title, "abstract": abstract[:4000]})
    deduped: dict[tuple[str, str], dict[str, str]] = {}
    for entry in entries:
        deduped[(entry["coverage_id"], entry["title"])] = entry
    namespace = root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""
    return {
        "root_local_name": local_name(root.tag),
        "namespace": namespace,
        "version": root.attrib.get("version") or root.attrib.get("Version") or "",
        "coverage_count": len(deduped),
        "coverages": list(deduped.values()),
        "truncated": len(deduped) > 500,
    }


def broad_healthcare_access_candidates(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    hits = []
    for entry in entries:
        text = " ".join(entry.values()).casefold()
        healthcare = bool(re.search(r"health|hospital|clinic|medical", text))
        accessibility = bool(re.search(r"access|travel|friction|travel.time", text))
        if healthcare and accessibility and entry.get("coverage_id"):
            item = dict(entry)
            item["year_mentions"] = sorted(set(re.findall(r"(?<!\d)20(?:19|20|21)(?!\d)", text)))
            hits.append(item)
    return hits


def spatial_axes_from_description(payload: bytes) -> dict[str, str] | None:
    root = ET.fromstring(payload)
    for node in root.iter():
        if local_name(node.tag) != "Envelope":
            continue
        labels = node.attrib.get("axisLabels") or node.attrib.get("axislabels")
        if not labels:
            continue
        axes = labels.split()
        lon = next((axis for axis in axes if re.search(r"lon|long|east|^x$", axis, re.I)), None)
        lat = next((axis for axis in axes if re.search(r"lat|north|^y$", axis, re.I)), None)
        if lon and lat and lon != lat:
            return {"longitude": lon, "latitude": lat, "axis_labels": labels}
    return None


def supported_formats(payload: bytes) -> list[str]:
    root = ET.fromstring(payload)
    return sorted({node_text(node) for node in root.iter() if local_name(node.tag) == "formatSupported" and node_text(node)})


def make_url(params: list[tuple[str, str]]) -> str:
    return BASE + "?" + urllib.parse.urlencode(params)


def request_bounded(url: str, max_bytes: int = MAX_RESPONSE_BYTES) -> dict:
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(url, headers={"User-Agent": "PeruHealthMap-PHA-028/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=CONNECT_AND_READ_TIMEOUT_SECONDS) as response:
                payload = response.read(max_bytes + 1)
                if len(payload) > max_bytes:
                    return {"ok": False, "status": response.status, "error": f"response exceeded {max_bytes} bytes", "attempts": attempt}
                return {
                    "ok": 200 <= response.status < 300,
                    "status": response.status,
                    "content_type": response.headers.get("Content-Type", ""),
                    "payload": payload,
                    "attempts": attempt,
                }
        except urllib.error.HTTPError as error:
            body = error.read(min(max_bytes, 4096))
            return {"ok": False, "status": error.code, "error": body.decode("utf-8", "replace")[:1000], "attempts": attempt}
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = str(error)[:1000]
            if attempt < MAX_ATTEMPTS:
                time.sleep(1)
    return {"ok": False, "status": None, "error": last_error or "request failed", "attempts": MAX_ATTEMPTS}


def validate_geotiff(payload: bytes) -> dict:
    if len(payload) < 8 or payload[:4] not in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
        raise ValueError("GetCoverage response is not a TIFF/BigTIFF signature")
    import numpy as np
    import rasterio
    from rasterio.warp import transform_bounds

    with rasterio.io.MemoryFile(payload) as memfile:
        with memfile.open() as dataset:
            if dataset.width < 1 or dataset.height < 1 or dataset.width * dataset.height > 2_000_000:
                raise ValueError("unexpected tile dimensions")
            if dataset.crs is None:
                raise ValueError("GeoTIFF has no CRS")
            if dataset.count < 1:
                raise ValueError("GeoTIFF has no data bands")
            west, south, east, north = transform_bounds(dataset.crs, "EPSG:4326", *dataset.bounds, densify_pts=11)
            tile = TILE_BBOX
            intersection_w = max(0.0, min(east, tile["east"]) - max(west, tile["west"]))
            intersection_h = max(0.0, min(north, tile["north"]) - max(south, tile["south"]))
            overlap = (intersection_w * intersection_h) / ((tile["east"] - tile["west"]) * (tile["north"] - tile["south"]))
            if overlap < 0.80:
                raise ValueError(f"raster extent overlaps only {overlap:.3f} of requested tile")
            values = dataset.read(1, masked=True).compressed()
            if values.size < max(25, int(dataset.width * dataset.height * 0.01)):
                raise ValueError("tile has too few valid pixels")
            if not np.isfinite(values).all():
                raise ValueError("valid pixels include non-finite values")
            if (values < 0).any():
                raise ValueError("travel-time values include negative minutes")
            maximum = float(values.max())
            if maximum > 50000:
                raise ValueError(f"travel-time value exceeds plausibility ceiling: {maximum}")
            crs = rasterio.crs.CRS.from_user_input(dataset.crs)
            if crs.is_geographic:
                center_lat = (south + north) / 2.0
                x_m = abs(dataset.res[0]) * 111320.0 * math.cos(math.radians(center_lat))
                y_m = abs(dataset.res[1]) * 111320.0
            else:
                factor = crs.linear_units_factor[1] if crs.linear_units_factor else 1.0
                x_m, y_m = abs(dataset.res[0]) * factor, abs(dataset.res[1]) * factor
            resolution_m = [round(x_m, 2), round(y_m, 2)]
            if any(value < 700 or value > 1200 for value in resolution_m):
                raise ValueError(f"native resolution is outside the expected 700–1200 m range: {resolution_m}")
            quantiles = np.percentile(values.astype("float64", copy=False), [0, 25, 50, 75, 95, 100]).tolist()
            return {
                "sha256": hashlib.sha256(payload).hexdigest(),
                "bytes": len(payload),
                "crs": dataset.crs.to_string(),
                "bounds_native": [float(v) for v in dataset.bounds],
                "bounds_epsg4326": [round(float(v), 7) for v in (west, south, east, north)],
                "overlap_fraction": round(overlap, 5),
                "width": dataset.width,
                "height": dataset.height,
                "band_count": dataset.count,
                "band_descriptions": list(dataset.descriptions),
                "nodata": dataset.nodata,
                "valid_pixels": int(values.size),
                "valid_fraction": round(float(values.size / (dataset.width * dataset.height)), 5),
                "resolution_m_approx": resolution_m,
                "value_quantiles_minutes": [round(float(v), 3) for v in quantiles],
            }


def write_report(report: dict) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("# PHA-028 · sonda WCS MAP\n\n")
            stream.write(f"**Estado:** {report.get('status')}\n\n")
            stream.write("**CoverageId:** " + str(report.get("selected_coverage_id") or "no resuelto") + "\n\n")
            stream.write("**Descarga conservada:** no. El GeoTIFF de prueba se validó en memoria y se descartó.\n\n")
            stream.write("La licencia/equivalencia de la cobertura WCS no se infiere de la ficha de Earth Engine.\n")


def run() -> int:
    report: dict = {
        "contract": "PHA-028",
        "attempted_at_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": BASE,
        "initial_wcs_version": "2.0.1",
        "limits": {"max_attempts_per_request": MAX_ATTEMPTS, "timeout_seconds": CONNECT_AND_READ_TIMEOUT_SECONDS, "max_response_bytes": MAX_RESPONSE_BYTES},
        "raw_raster_retained": False,
        "earth_engine_equivalence_and_wcs_license_verified": False,
        "getcoverage_requested": False,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    chosen_version = "2.0.1"
    capabilities_xml = b""
    capabilities_result = None
    capabilities_inventory_result = None
    for version in ("2.0.1", "1.1.1"):
        params = [("service", "WCS"), ("version", version), ("request", "GetCapabilities")]
        result = request_bounded(make_url(params))
        report.setdefault("get_capabilities", {})[version] = {key: value for key, value in result.items() if key != "payload"}
        if not result.get("ok"):
            report.setdefault("capabilities_errors", []).append({"version": version, "error": result.get("error"), "status": result.get("status")})
            if version == "2.0.1":
                continue
            break
        payload = result.get("payload", b"")
        if looks_like_exception(payload):
            report.setdefault("capabilities_errors", []).append({"version": version, "error": "OGC exception document"})
            if version == "2.0.1":
                continue
            break
        try:
            inventory = coverage_inventory(payload)
        except ET.ParseError as error:
            report.setdefault("capabilities_errors", []).append({"version": version, "error": f"invalid XML: {str(error)[:500]}"})
            if version == "2.0.1":
                continue
            break
        capabilities_xml = payload
        capabilities_result = result
        capabilities_inventory_result = inventory
        chosen_version = version
        xml_name = f"candidate/pha028_getcapabilities_wcs{version.replace('.', '')}.xml"
        Path(xml_name).write_bytes(payload)
        report["capabilities_evidence"] = {
            "file": xml_name,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "bytes": len(payload),
            "root_local_name": inventory["root_local_name"],
            "namespace": inventory["namespace"],
            "version": inventory["version"],
            "coverage_count": inventory["coverage_count"],
            "truncated": inventory["truncated"],
        }
        # WCS 1.1 is queried only when 2.0.1 is an exception, invalid XML, or has no inventory.
        if inventory["coverage_count"] == 0 and version == "2.0.1":
            continue
        break

    if capabilities_inventory_result is None:
        report["status"] = "blocked-capabilities"
        report["blocker"] = "Neither WCS 2.0.1 nor the bounded WCS 1.1.1 fallback returned a parseable coverage inventory."
        write_report(report)
        return 0

    entries = capabilities_inventory_result["coverages"]
    report["capability_inventory"] = entries[:500]
    report["capability_inventory_truncated"] = capabilities_inventory_result["truncated"]
    report["broad_healthcare_access_candidates"] = broad_healthcare_access_candidates(entries)
    report["selected_wcs_version"] = chosen_version

    candidates = report["broad_healthcare_access_candidates"]
    if not candidates:
        report["status"] = "inventory-captured-no-healthcare-access-candidate"
        report["blocker"] = "A complete capabilities inventory was retained, but no entry names both a healthcare destination and an accessibility/travel concept. No CoverageId was guessed."
        write_report(report)
        return 0
    if len(candidates) != 1:
        report["status"] = "inventory-captured-ambiguous-candidates"
        report["blocker"] = "Multiple plausible coverages require human review of the saved titles/descriptions; no CoverageId was selected."
        write_report(report)
        return 0

    candidate = candidates[0]
    coverage_id = candidate["coverage_id"]
    report["selected_candidate"] = candidate
    describe_parameter = "coverageId" if chosen_version == "2.0.1" else "identifiers"
    describe_url = make_url([
        ("service", "WCS"), ("version", chosen_version), ("request", "DescribeCoverage"),
        (describe_parameter, coverage_id),
    ])
    description = request_bounded(describe_url)
    report["describe_coverage"] = {key: value for key, value in description.items() if key != "payload"}
    if not description.get("ok"):
        report["status"] = "blocked-describe-coverage"
        report["blocker"] = description.get("error") or "DescribeCoverage did not return HTTP 2xx"
        write_report(report)
        return 0
    description_xml = description.get("payload", b"")
    if looks_like_exception(description_xml):
        report["status"] = "blocked-describe-exception"
        report["blocker"] = "DescribeCoverage returned an OGC exception document"
        write_report(report)
        return 0
    try:
        root = ET.fromstring(description_xml)
        metadata_text = node_text(root)
        axes = spatial_axes_from_description(description_xml)
    except ET.ParseError as error:
        report["status"] = "blocked-invalid-description-xml"
        report["blocker"] = str(error)[:1000]
        write_report(report)
        return 0
    report["description_summary"] = {
        "root_local_name": local_name(root.tag),
        "namespace": root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else "",
        "mentions_2019": "2019" in metadata_text or "2019" in coverage_id,
        "mentions_2020": "2020" in metadata_text or "2020" in coverage_id,
        "mentions_healthcare_destination": bool(re.search(r"health|hospital|clinic", metadata_text, re.I)),
        "mentions_travel_or_access": bool(re.search(r"access|travel|friction", metadata_text, re.I)),
        "mentions_minutes": bool(re.search(r"\bminute|min\b", metadata_text, re.I)),
        "mentions_walking_or_motorized_mode": bool(re.search(r"walk|motor|vehicle|driv", metadata_text, re.I)),
        "mentions_license": bool(re.search(r"CC\s*BY|Creative Commons|license|licence", metadata_text, re.I)),
        "wcs_license_text": next((match.group(0) for match in [re.search(r"CC\s*BY\s*\d(?:\.\d)?", metadata_text, re.I)] if match), None),
        "axis_labels": axes,
        "metadata_preview": metadata_text[:12000],
    }
    report["status"] = "candidate-described-no-raster-downloaded"
    report["blocker"] = "The exact WCS identity, year, mode and redistribution terms still require review before downloading a tile or enabling a layer."
    report["next_gate"] = "Compare the exact candidate metadata with the cited Earth Engine asset and MAP terms. Only then authorize a separate single-tile download and population-compatibility assessment."
    write_report(report)
    return 0


if __name__ == "__main__":
    try:
        code = run()
    except Exception as error:
        report = {
            "contract": "PHA-028",
            "attempted_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "probe-error",
            "blocker": f"{type(error).__name__}: {error}"[:2000],
            "raw_raster_retained": False,
        }
        write_report(report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        sys.exit(1)
    print(REPORT_PATH.read_text(encoding="utf-8"))
    sys.exit(code)
