"""Validate a browser-acquired MINSA snapshot against the current RENIPRESS cut."""
import argparse
import gzip
import hashlib
import json
import re
import shutil
from pathlib import Path

MIN_LINKED = 8000
MIN_ROWS = 100000
MIN_MATCH_RATE = 0.99

def code_key(value):
    return str(value or "").strip().lstrip("0") or "0"

def validate(snapshot_path, registry_path):
    raw = Path(snapshot_path).read_bytes()
    try:
        data = json.loads(gzip.decompress(raw))
    except (OSError, ValueError, gzip.BadGzipFile) as exc:
        raise ValueError("Snapshot .json.gz ilegible") from exc
    registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    q = data.get("quality", {})
    if data.get("schema_version") != 1 or data.get("status") != "validated":
        raise ValueError("Snapshot sin estado validado")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data.get("snapshot_date", ""))):
        raise ValueError("Fecha de corte inválida")
    if not re.fullmatch(r"[a-f0-9]{64}", str(data.get("raw_sha256", ""))):
        raise ValueError("SHA-256 del ZIP ausente")
    if not re.fullmatch(r"[a-f0-9]{64}", str(data.get("csv_sha256", ""))):
        raise ValueError("SHA-256 del CSV ausente")
    if q.get("source_rows", 0) < MIN_ROWS or q.get("linked_facilities", 0) < MIN_LINKED or q.get("matched_row_rate", 0) < MIN_MATCH_RATE:
        raise ValueError("Snapshot no supera mínimos de filas o cruce")
    if q.get("departments") != 25 or len(q.get("department_names", [])) != 25:
        raise ValueError("El cruce no cubre los 25 departamentos")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(data.get("registry_snapshot_date", ""))):
        raise ValueError("Falta la fecha de corte RENIPRESS del cruce")
    if len(data.get("records", [])) != q.get("linked_facilities") or len({r.get("id") for r in data.get("records", [])}) != len(data.get("records", [])):
        raise ValueError("Conteo de IPRESS enlazadas o unicidad incorrectos")
    if len(data.get("unmatched", [])) != q.get("unlinked_facilities"):
        raise ValueError("Los códigos sin cruce no están conservados en calidad")
    registry_ids = {str(r.get("id")) for r in registry.get("records", [])}
    if data.get("registry_snapshot_date") != registry.get("snapshot_date"):
        raise ValueError("La fecha del cruce no coincide con el RENIPRESS usado")
    if any(str(r.get("id")) not in registry_ids for r in data["records"]):
        raise ValueError("Un código del snapshot no existe en el RENIPRESS enlazado")
    for row in data["records"]:
        counts = row.get("profession_counts")
        if not isinstance(counts, dict) or any(not isinstance(k, str) or not isinstance(v, int) or v < 0 for k, v in counts.items()):
            raise ValueError("Agregados por profesión inválidos")
    ids = [r.get("id") for r in registry.get("records", [])]
    if len(ids) != len(set(ids)):
        raise ValueError("RENIPRESS contiene códigos duplicados")
    return data

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default="data/personnel.json.gz")
    ap.add_argument("--registry", default="data/registry.json")
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    d = validate(a.snapshot, a.registry)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.snapshot, a.output)
    print(json.dumps({"snapshot_date": d["snapshot_date"], "registry_snapshot_date": d["registry_snapshot_date"], **d["quality"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
