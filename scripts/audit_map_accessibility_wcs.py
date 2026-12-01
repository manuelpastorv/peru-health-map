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
MAX_RESPONSE_BYTES = 16 * 1024 * 1024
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


def discover_healthcare_2019_coverages(payload: bytes) -> list[dict[str, str]]:
    if looks_like_exception(payload):
        return []
    root = ET.fromstring(payload)
    found: list[dict[str, str]] = []
    for summary in descendants(root, "CoverageSummary"):
        identifiers = descendants(summary, "CoverageId")
        if not identifiers:
            identifiers = descendants(summary, "Identifier")
        if not identifiers:
            continue
        coverage_id = node_text(identifiers[0])
        title_nodes = descendants(summary, "Title")
        title = node_text(title_nodes[0]) if title_nodes else ""
        searchable = (coverage_id + " " + title).casefold()
        has_healthcare = "healthcare" in searchable or ("health" in searchable and "care" in searchable)
        if has_healthcare and "2019" in searchable and "access" in searchable:
            found.append({"coverage_id": coverage_id, "title": title})
    unique: dict[str, dict[str, str]] = {}
    for candidate in found:
        unique[candidate["coverage_id"]] = candidate
    return list(unique.values())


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
        "wcs_version": "2.0.1",
        "limits": {"max_attempts_per_request": MAX_ATTEMPTS, "timeout_seconds": CONNECT_AND_READ_TIMEOUT_SECONDS, "max_response_bytes": MAX_RESPONSE_BYTES},
        "requested_tile_epsg4326": TILE_BBOX,
        "raw_raster_retained": False,
        "earth_engine_equivalence_and_wcs_license_verified": False,
    }
    capabilities_url = make_url([("service", "WCS"), ("version", "2.0.1"), ("request", "GetCapabilities")])
    capabilities = request_bounded(capabilities_url)
    report["get_capabilities"] = {key: value for key, value in capabilities.items() if key != "payload"}
    if not capabilities.get("ok"):
        report["status"] = "blocked-network-or-http"
        report["blocker"] = capabilities.get("error") or "GetCapabilities did not return HTTP 2xx"
        write_report(report)
        return 0
    payload = capabilities.get("payload", b"")
    if looks_like_exception(payload):
        report["status"] = "blocked-wcs-exception"
        report["blocker"] = "GetCapabilities returned an OGC exception document"
        write_report(report)
        return 0
    try:
        candidates = discover_healthcare_2019_coverages(payload)
    except ET.ParseError as error:
        report["status"] = "blocked-invalid-capabilities-xml"
        report["blocker"] = str(error)[:1000]
        write_report(report)
        return 0
    report["candidate_coverages"] = candidates
    if len(candidates) != 1:
        report["status"] = "blocked-no-exact-coverage" if not candidates else "blocked-ambiguous-coverage"
        report["blocker"] = "No unique CoverageId/title identified as healthcare accessibility for 2019; do not guess."
        write_report(report)
        return 0
    coverage_id = candidates[0]["coverage_id"]
    report["selected_coverage_id"] = coverage_id
    describe_url = make_url([
        ("service", "WCS"), ("version", "2.0.1"), ("request", "DescribeCoverage"), ("coverageId", coverage_id)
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
        axes = spatial_axes_from_description(description_xml)
        formats = supported_formats(payload)
        metadata_text = node_text(ET.fromstring(description_xml))
    except ET.ParseError as error:
        report["status"] = "blocked-invalid-description-xml"
        report["blocker"] = str(error)[:1000]
        write_report(report)
        return 0
    report["axis_labels"] = axes
    report["supported_formats"] = formats
    report["description_mentions_2019"] = "2019" in metadata_text or "2019" in coverage_id
    report["description_mentions_minutes"] = bool(re.search(r"\bminute|min\b", metadata_text, re.I))
    report["wcs_license_text"] = next((match.group(0) for match in [re.search(r"CC\s*BY\s*\d(?:\.\d)?", metadata_text, re.I)] if match), None)
    if not axes or not any("tiff" in value.casefold() for value in formats):
        report["status"] = "blocked-wcs-axis-or-format"
        report["blocker"] = "DescribeCoverage lacks recognizable longitude/latitude axis labels or GeoTIFF is absent from GetCapabilities."
        write_report(report)
        return 0
    lon_axis, lat_axis = axes["longitude"], axes["latitude"]
    tile_url = make_url([
        ("service", "WCS"), ("version", "2.0.1"), ("request", "GetCoverage"),
        ("coverageId", coverage_id), ("format", "image/tiff"),
        ("subset", f"{lon_axis}({TILE_BBOX['west']},{TILE_BBOX['east']})"),
        ("subset", f"{lat_axis}({TILE_BBOX['south']},{TILE_BBOX['north']})"),
    ])
    tile = request_bounded(tile_url)
    report["get_coverage_tile"] = {key: value for key, value in tile.items() if key != "payload"}
    if not tile.get("ok"):
        report["status"] = "blocked-tile-download"
        report["blocker"] = tile.get("error") or "GetCoverage tile did not return HTTP 2xx"
        write_report(report)
        return 0
    try:
        report["tile_validation"] = validate_geotiff(tile.get("payload", b""))
    except Exception as error:
        report["status"] = "blocked-tile-validation"
        report["blocker"] = str(error)[:1000]
        write_report(report)
        return 0
    report["status"] = "tile-valid-license-and-equivalence-review-required"
    report["next_gate"] = "Verify the exact WCS product's 2019 definition and redistribution terms, then audit compatible population weighting before enabling a user-facing layer."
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
