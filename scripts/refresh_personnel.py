"""Build a reproducible, geocoded aggregate of MINSA HISMINSA outpatient staff."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

SOURCE_URL = "https://files.minsa.gob.pe/s/d5qo7bx7rEE5HLD/download"
SOURCE_PAGE = "https://www.minsa.gob.pe/reunis/?op=3&niv=9&tbl=2"
HOSTS = {"files.minsa.gob.pe", "minsa.gob.pe", "www.minsa.gob.pe"}
REQUIRED = {"fecha_proc", "diresa", "categoria", "cod_ipress", "profesion", "n_prof"}
MIN_ROWS = 100_000
MIN_LINKED = 8_000
MIN_MATCH_RATE = 0.99
DEPARTMENTS = {"AMAZONAS", "ANCASH", "APURIMAC", "AREQUIPA", "AYACUCHO", "CAJAMARCA", "CALLAO", "CUSCO", "HUANCAVELICA", "HUANUCO", "ICA", "JUNIN", "LA LIBERTAD", "LAMBAYEQUE", "LIMA", "LORETO", "MADRE DE DIOS", "MOQUEGUA", "PASCO", "PIURA", "PUNO", "SAN MARTIN", "TACNA", "TUMBES", "UCAYALI"}

def code_key(value):
    return str(value or "").strip().lstrip("0") or "0"

def fetch(url):
    from urllib.parse import urlparse
    p = urlparse(url)
    if p.scheme != "https" or p.hostname not in HOSTS or p.username or p.password or p.port not in (None, 443):
        raise ValueError("La URL de fuente no pertenece al dominio oficial autorizado")
    req = urllib.request.Request(url, headers={"User-Agent": "SaludAbiertaPeru/1.0 public-data-research"})
    with urllib.request.urlopen(req, timeout=60) as response:
        from urllib.parse import urlparse as parse
        if parse(response.geturl()).hostname not in HOSTS:
            raise ValueError("La descarga redirigió fuera del dominio autorizado")
        raw = response.read(60 * 1024 * 1024 + 1)
    if len(raw) > 60 * 1024 * 1024:
        raise ValueError("El ZIP excede el límite de 60 MiB")
    return raw

def normalize(raw_zip, registry, min_rows=MIN_ROWS, min_linked=MIN_LINKED, min_match_rate=MIN_MATCH_RATE, required_departments=DEPARTMENTS):
    if not isinstance(raw_zip, (bytes, bytearray)) or not zipfile.is_zipfile(io.BytesIO(raw_zip)):
        raise ValueError("La fuente no es un ZIP válido")
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as zf:
        members = [n for n in zf.namelist() if n.lower().endswith(".csv") and not n.endswith("/")]
        if len(members) != 1:
            raise ValueError("Se esperaba exactamente un CSV en el ZIP")
        csv_bytes = zf.read(members[0])
    try:
        text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = csv_bytes.decode("cp1252")
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    headers = {str(h or "").strip().lower() for h in (reader.fieldnames or [])}
    if not REQUIRED.issubset(headers):
        raise ValueError("Esquema HISMINSA inesperado; faltan " + ", ".join(sorted(REQUIRED - headers)))
    locations = {}
    for r in registry.get("records", []):
        k = code_key(r.get("id"))
        if not k or k in locations:
            raise ValueError("RENIPRESS no tiene claves IPRESS únicas para cruzar")
        locations[k] = r
    counts = defaultdict(Counter)
    raw_counts = defaultdict(Counter)
    seen = set()
    departments = set()
    dates = set()
    source_rows = 0
    total_professionals = 0
    matched_rows = 0
    source_ids = set()
    csv_hash = hashlib.sha256(csv_bytes).hexdigest()
    for line, row in enumerate(reader, 2):
        if None in row or any(v is None for v in row.values()):
            raise ValueError("Fila HISMINSA con cantidad de columnas inválida: " + str(line))
        code = code_key(row.get("cod_ipress"))
        profession = " ".join(str(row.get("profesion", "")).split()).upper()
        diresa = " ".join(str(row.get("diresa", "")).split()).upper()
        if not code or not profession or not diresa:
            raise ValueError("Identificador, profesión o DIRESA vacío en fila " + str(line))
        try:
            n = int(str(row.get("n_prof", "")).strip())
        except ValueError as exc:
            raise ValueError("n_prof no es un entero en fila " + str(line)) from exc
        if n < 0:
            raise ValueError("n_prof negativo en fila " + str(line))
        try:
            stamp = dt.datetime.strptime(str(row.get("fecha_proc", "")).strip(), "%d/%m/%Y %H:%M:%S")
        except ValueError as exc:
            raise ValueError("fecha_proc ambigua o inválida en fila " + str(line)) from exc
        dates.add(stamp.date().isoformat())
        departments.add(diresa)
        source_ids.add(code)
        source_rows += 1
        total_professionals += n
        key = tuple(str(row.get(k, "")).strip() for k in ("fecha_proc", "diresa", "red", "microred", "categoria", "cod_ipress", "eess", "profesion", "contrato", "edad", "sexo"))
        if key in seen:
            raise ValueError("Fila HISMINSA duplicada en dimensiones fuente: " + str(line))
        seen.add(key)
        if code in locations:
            counts[code][profession] += n
            matched_rows += 1
        else:
            raw_counts[code][profession] += n
    if len(dates) != 1:
        raise ValueError("El archivo combina más de una fecha de corte")
    if source_rows < min_rows:
        raise ValueError("El corte HISMINSA es menor al umbral de plausibilidad")
    if not source_rows or matched_rows / source_rows < min_match_rate:
        raise ValueError("La tasa de cruce por código IPRESS es inferior al umbral")
    if not required_departments.issubset({str(locations[k].get("department", "")).upper() for k in counts}):
        missing = sorted(required_departments - {str(locations[k].get("department", "")).upper() for k in counts})
        raise ValueError("Faltan departamentos en el cruce de establecimientos: " + ", ".join(missing))
    if len(counts) < min_linked:
        raise ValueError("Muy pocos establecimientos cruzan con RENIPRESS")
    records = []
    for source_code, profession_counts in counts.items():
        location = locations[source_code]
        records.append({"id": location["id"], "profession_counts": dict(sorted(profession_counts.items()))})
    records.sort(key=lambda r: r["id"])
    unmatched = [{"source_code": k, "profession_counts": dict(sorted(v.items()))} for k, v in sorted(raw_counts.items())]
    return {
        "schema_version": 1,
        "status": "validated",
        "publisher": "Ministerio de Salud del Perú · REUNIS",
        "dataset": "Profesionales de salud que brindan atención en consulta externa · HISMINSA Integración",
        "source_page": SOURCE_PAGE,
        "download_url": SOURCE_URL,
        "license": "La descarga no indica una licencia de reutilización explícita; atribución visible al MINSA/REUNIS.",
        "snapshot_date": next(iter(dates)),
        "registry_snapshot_date": registry.get("snapshot_date"),
        "raw_sha256": hashlib.sha256(raw_zip).hexdigest(),
        "csv_sha256": csv_hash,
        "quality": {
            "source_rows": source_rows,
            "source_facilities": len(source_ids),
            "linked_facilities": len(counts),
            "unlinked_facilities": len(raw_counts),
            "matched_rows": matched_rows,
            "unmatched_rows": source_rows - matched_rows,
            "matched_row_rate": round(matched_rows / source_rows, 6),
            "profession_categories": len({p for c in counts.values() for p in c}),
            "professionals_reported": total_professionals,
            "geocoded_linked_facilities": sum(1 for r in records if locations[code_key(r["id"])].get("lat") is not None and locations[code_key(r["id"])].get("lng") is not None),
            "departments": len({str(locations[k].get("department", "")).upper() for k in counts}),
            "department_names": sorted({str(locations[k].get("department", "")).upper() for k in counts}),
        },
        "records": records,
        "unmatched": unmatched,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=SOURCE_URL)
    ap.add_argument("--source-file")
    ap.add_argument("--registry", default="data/registry.json")
    ap.add_argument("--output", default="data/personnel.json")
    args = ap.parse_args()
    raw = Path(args.source_file).read_bytes() if args.source_file else fetch(args.url)
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    data = normalize(raw, registry)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"snapshot_date": data["snapshot_date"], "raw_sha256": data["raw_sha256"], **data["quality"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
