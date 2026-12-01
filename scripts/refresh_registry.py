"""Prepare a candidate RENIPRESS snapshot. Never publish on download failure."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import tempfile
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from urllib.request import Request, HTTPRedirectHandler, build_opener

CATALOG = "https://www.datosabiertos.gob.pe/dataset/registro-nacional-de-entidades-prestadoras-de-servicios-de-salud-renipress"
HOSTS = {"www.datosabiertos.gob.pe", "datosabiertos.gob.pe"}
ALIASES = {
    "id": ["COD_IPRESS", "CODIGO_IPRESS", "CODIGO_RENIPRESS", "CODIGO_UNICO_IPRESS"],
    "name": ["NOMBRE", "NOMBRE_IPRESS", "NOMBRE_DE_LA_IPRESS", "NOMBRE_ESTABLECIMIENTO"],
    "department": ["DEPARTAMENTO", "NOMBRE_DEPARTAMENTO", "NOM_DEPARTAMENTO"],
    "province": ["PROVINCIA", "NOMBRE_PROVINCIA", "NOM_PROVINCIA"],
    "district": ["DISTRITO", "NOMBRE_DISTRITO", "NOM_DISTRITO"],
    "ubigeo": ["UBIGEO", "COD_UBIGEO", "CODIGO_UBIGEO", "CODIGO_DE_UBIGEO"],
    "category": ["CATEGORIA", "CATEGORIA_IPRESS", "CATEGORIA_DE_LA_IPRESS"],
    "classification": ["CLASIFICACION", "CLASIFICACION_IPRESS", "CLASIFICACION_DE_LA_IPRESS"],
    "facility_type": ["TIPO_ESTABLECIMIENTO", "TIPO_DE_ESTABLECIMIENTO_DE_SALUD"],
    "institution": ["INSTITUCION", "TIPO_INSTITUCION", "TIPO_DE_INSTITUCION"],
    "state": ["ESTADO", "ESTADO_IPRESS", "ESTADO_DE_LA_IPRESS"],
    "address": ["DIRECCION", "DIRECCION_IPRESS", "DIRECCION_DE_LA_IPRESS"],
    "hours": ["HORARIO", "HORARIO_IPRESS", "HORARIO_DE_LA_IPRESS"],
    "lat": ["LATITUD", "LATITUD_SUR", "LAT", "LATITUD_Y", "NORTE"],
    "lng": ["LONGITUD", "LONGITUD_ESTE", "LONGITUD_OESTE", "LNG", "LONGITUD_X", "ESTE"],
}
REQUIRED = {"id", "name", "department", "province", "district", "state", "category", "lat", "lng"}
DEPARTMENTS = {
    "AMAZONAS", "ANCASH", "APURIMAC", "AREQUIPA", "AYACUCHO", "CAJAMARCA",
    "CALLAO", "CUSCO", "HUANCAVELICA", "HUANUCO", "ICA", "JUNIN", "LA LIBERTAD",
    "LAMBAYEQUE", "LIMA", "LORETO", "MADRE DE DIOS", "MOQUEGUA", "PASCO",
    "PIURA", "PUNO", "SAN MARTIN", "TACNA", "TUMBES", "UCAYALI",
}
MAX_BYTES = 100 * 1024 * 1024

def key(value):
    return re.sub(r"[^A-Z0-9]+", "_", unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().upper()).strip("_")

def clean(value):
    return " ".join(str(value or "").split())[:500]

def trusted(url):
    p = urlparse(url)
    if p.scheme != "https" or p.hostname not in HOSTS or p.username or p.password or p.port not in (None, 443):
        raise ValueError("Fuente fuera de la lista permitida")
    return url

class TrustedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        trusted(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(url):
    trusted(url)
    opener = build_opener(TrustedRedirect())
    with opener.open(Request(url, headers={"User-Agent": "SaludAbiertaPeru/1.0 public-data-research"}), timeout=60) as response:
        trusted(response.geturl())
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Archivo excede límite de descarga")
        return raw, response.geturl()

def date_from_url(url):
    name = unquote(urlparse(url).path).split("/")[-1]
    m = re.fullmatch(r"RENIPRESS[_ -](\d{2})[-_](\d{2})[-_](\d{4})(?:[_ -]\d+)?\.csv", name, re.I)
    if not m:
        raise ValueError("Nombre del archivo no permite determinar un corte RENIPRESS inequívoco")
    day, month, year = map(int, m.groups())
    return dt.date(year, month, day).isoformat()

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.urls.extend(value for key_, value in attrs if key_ == "href" and value)

def discover(previous=0):
    raw, final = fetch(CATALOG)
    parser = Links()
    parser.feed(raw.decode("utf-8", errors="replace"))
    candidates = {}
    for href in parser.urls:
        url = urljoin(final, href)
        try:
            trusted(url)
            date = date_from_url(url)
        except ValueError:
            continue
        candidates[date] = url
    if not candidates:
        raise ValueError("No se identificó un CSV directo con fecha en el catálogo; usar enlace oficial explícito")
    dates = sorted(candidates, reverse=True)
    if previous >= len(dates):
        raise ValueError('No existe corte histórico en el catálogo para el índice solicitado')
    return candidates[dates[previous]]

def point(lat, lng):
    try:
        lat, lng = float(lat.replace(",", ".")), float(lng.replace(",", "."))
        if math.isfinite(lat) and math.isfinite(lng) and -19 <= lat <= 1 and -82 <= lng <= -68:
            return lat, lng
    except (ValueError, AttributeError):
        pass
    return None, None

def normalize(raw, source, snapshot_date, minimum=1000, required_departments=DEPARTMENTS):
    try:
        text = raw.decode("utf-8-sig")
        encoding = "utf-8-sig"
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
        encoding = "cp1252"
    if "\x00" in text:
        raise ValueError("CSV contiene bytes nulos")
    try:
        dialect = csv.Sniffer().sniff(text[:32768], delimiters=",;\t|")
    except csv.Error as exc:
        raise ValueError("No se pudo identificar el delimitador") from exc
    reader = csv.DictReader(io.StringIO(text), dialect=dialect, strict=True)
    headers = reader.fieldnames or []
    normalized = [key(h) for h in headers]
    print("Columnas del CSV (solo esquema): " + ", ".join(normalized))
    if len(normalized) != len(set(normalized)):
        raise ValueError("Cabeceras duplicadas o ambiguas")
    mapping = {}
    for field, aliases in ALIASES.items():
        matches = [h for h in headers if key(h) in aliases]
        if not matches and field in {"lat", "lng"}:
            # Match explicitly named coordinate axes only; do not guess X/Y.
            token = "LATITUD" if field == "lat" else "LONGITUD"
            matches = [h for h in headers if token in key(h).split("_")]
        if len(matches) > 1:
            raise ValueError("Campo ambiguo: " + field)
        if matches:
            mapping[field] = matches[0]
    if missing := REQUIRED - mapping.keys():
        raise ValueError("Columnas obligatorias ausentes: " + ", ".join(sorted(missing)))
    records, seen, quarantined = [], set(), []
    generated_name_labels = 0
    for n, row in enumerate(reader, 2):
        if None in row or any(v is None for v in row.values()):
            quarantined.append({"row": n, "reason": "field_count_mismatch"})
            if len(quarantined) > 25:
                raise ValueError("Más de 25 filas mal formadas; corte rechazado")
            continue
        r = {field: clean(row[column]) for field, column in mapping.items()}
        if not all(r.get(k) for k in ("id", "department", "province", "district")):
            raise ValueError("Identidad o territorio vacío en fila " + str(n))
        if not re.fullmatch(r"[0-9]{1,12}", r["id"]):
            raise ValueError("Código IPRESS no numérico o inesperado en fila " + str(n))
        identity = r["id"].lstrip("0") or "0"
        if identity in seen:
            raise ValueError("Código IPRESS duplicado: " + r["id"])
        seen.add(identity)
        if not r.get("name"):
            r["name"] = "IPRESS sin nombre publicado (" + r["id"] + ")"
            r["name_is_generated"] = True
            generated_name_labels += 1
        r["lat"], r["lng"] = point(r["lat"], r["lng"])
        records.append(r)
    total = len(records) + len(quarantined)
    if quarantined and (not total or len(quarantined) / total > 0.001):
        raise ValueError("Filas mal formadas superan 0,1%; corte rechazado")
    print("Filas estructuralmente excluidas: " + str(len(quarantined)) + " de " + str(total))
    departments = {key(r["department"]).replace("_", " ") for r in records}
    # Common administrative names normalized without guessing coverage.
    if "PROVINCIA CONSTITUCIONAL DEL CALLAO" in departments:
        departments.add("CALLAO")
    if len(records) < minimum or not required_departments.issubset(departments):
        raise ValueError("Corte no supera el control de tamaño/territorio; registros=" + str(len(records)) + "; faltantes=" + ",".join(sorted(required_departments-departments)))
    records.sort(key=lambda r: r["id"])
    mapped = sum(r["lat"] is not None for r in records)
    print("Coordenadas geográficas dentro del rango Perú: " + str(mapped) + "/" + str(len(records)))
    return {"schema_version": 1, "status": "validated", "publisher": "SUSALUD", "license": "Open Data Commons Attribution", "source": CATALOG, "download_url": source, "snapshot_date": snapshot_date, "raw_sha256": hashlib.sha256(raw).hexdigest(), "quality": {"records": len(records), "source_rows": total, "quarantined_rows": quarantined, "valid_coordinates": mapped, "missing_or_invalid_coordinates": len(records)-mapped, "generated_name_labels": generated_name_labels, "departments": sorted(departments), "encoding": encoding, "column_mapping": mapping}, "records": records}

def write_atomic(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Direct HTTPS CSV URL published by SUSALUD")
    group.add_argument("--discover", action="store_true")
    parser.add_argument("--output", default="data/registry.json")
    parser.add_argument("--previous", type=int, choices=(0,1,2), default=0, help="Select historical catalog snapshot")
    args = parser.parse_args()
    url = discover(args.previous) if args.discover else trusted(args.url)
    date = date_from_url(url)
    if date > dt.date.today().isoformat():
        raise ValueError("Corte futuro")
    raw, final = fetch(url)
    if date_from_url(final) != date:
        raise ValueError("Redirección cambió el corte")
    snapshot = normalize(raw, final, date)
    output = Path(args.output)
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        if previous.get("status") == "validated" and previous["snapshot_date"] > date:
            raise ValueError("No se permite retroceder el corte")
    write_atomic(output, snapshot)
    print(json.dumps({"date": date, "sha256": snapshot["raw_sha256"], **snapshot["quality"]}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
