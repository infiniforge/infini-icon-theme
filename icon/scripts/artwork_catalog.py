"""One CSV catalog for every place/category source; drafts are never searched."""
from pathlib import Path
import csv
import re
import xml.etree.ElementTree as ET

ARTWORK_DIR = Path(__file__).resolve().parents[1] / "place-category-artwork"
ALIAS_FILENAME = "icon_directory_aliases_regional.csv"

def normalized_alias(value):
    return re.sub(r"[^a-z0-9]+", "", value.lower())



def load_artwork_catalog(source_dir=ARTWORK_DIR, csv_path=None):
    ICON_SOURCE = Path(source_dir)
    ICON_ALIAS_CSV = Path(csv_path) if csv_path else ICON_SOURCE / ALIAS_FILENAME
    if not ICON_ALIAS_CSV.is_file():
        print(f"WARNING: icon alias CSV is missing: {ICON_ALIAS_CSV}; custom artwork will be skipped.", flush=True)
        return []
    output = []
    with ICON_ALIAS_CSV.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        header = next(reader, [])
        if len(header) < 3:
            print(f"WARNING: icon alias CSV has no directory/category columns: {ICON_ALIAS_CSV}; custom artwork will be skipped.", flush=True)
            return []
        for line, fields in enumerate(reader, 2):
            if not fields or not fields[0].strip():
                continue
            filename = fields[0].strip()
            if Path(filename).name != filename or not filename.lower().endswith(".svg"):
                print(f"WARNING: invalid icon filename at {ICON_ALIAS_CSV}:{line}: {filename!r}; skipping.", flush=True)
                continue
            aliases = list(dict.fromkeys(key for value in fields[2:] if (key := normalized_alias(value.strip()))))
            if not aliases:
                print(f"WARNING: no directory/category aliases at {ICON_ALIAS_CSV}:{line} for {filename}; skipping.", flush=True)
                continue
            corporate = ICON_SOURCE / "corporate" / filename
            alternate = ICON_SOURCE / "corporate alternates" / filename
            special = corporate.exists() or alternate.exists()
            place_path = corporate if special else ICON_SOURCE / filename
            category_path = alternate if special else ICON_SOURCE / filename
            place_data = None
            category_data = None

            def read_artwork(path, kind):
                if not path.is_file():
                    print(f"WARNING: missing icon artwork {path}; skipping its {kind} aliases and continuing with normal fallbacks.", flush=True)
                    return None
                try:
                    data = path.read_bytes()
                    if ET.fromstring(data).tag.rsplit("}", 1)[-1] != "svg":
                        raise ValueError("root element is not SVG")
                    return data
                except Exception as error:
                    print(f"WARNING: unusable icon artwork {path} ({error}); skipping its {kind} aliases and continuing with normal fallbacks.", flush=True)
                    return None

            if special:
                place_data = read_artwork(place_path, "place")
                category_data = read_artwork(category_path, "category/release")
            else:
                shared_path = place_path
                shared_data = read_artwork(shared_path, "place/category")
                place_data = category_data = shared_data
            output.append({
                "filename": filename,
                "description": fields[1].strip() if len(fields) > 1 else "",
                "aliases": aliases,
                "special": special,
                "place_data": place_data,
                "category_data": category_data,

            })
    return output




def preferred_sources(rows, kind="place_data"):
    """CSV order is priority: the first available source claims each alias."""
    result = {}
    for row in rows:
        if row[kind] is not None:
            for name in row["aliases"]:
                result.setdefault(name, row)
    return result
