"""Load a SEPOMEX-style text file into the dynamic array.

The official export is pipe-separated, one settlement per line, in this
column order:

    0 codigo, 1 asentamiento, 2 tipo, 3 municipio, 4 estado,
    5 ciudad, 13 zona

If the surprise file moves a column, change DEFAULT_COLUMNS. Nothing else
in the engine knows the file layout.

Lines we cannot trust are skipped and counted. They are not guessed.
Duplicates are the same postal code, normalized neighborhood, and
municipality; the first copy is kept.
"""

from pathlib import Path

from meridasearch.dynamic_array import DynamicArray
from meridasearch.hash_table import HashTable
from meridasearch.record import PostalRecord
from meridasearch.textutil import municipality_key, normalize


# Indexes in the SEPOMEX row. This is the piece to edit on pitch day if the
# mystery file reorders columns. Set a field to None when the file has no
# such column.
DEFAULT_COLUMNS = {
    "codigo": 0,
    "asentamiento": 1,
    "tipo": 2,
    "municipio": 3,
    "estado": 4,
    "ciudad": 5,
    "zona": 13,
}


class CatalogFormatError(Exception):
    """The file is an archive or XML, not a text catalog we can scan."""


class LoadReport:
    __slots__ = ("kept", "skipped", "duplicates", "reasons")

    def __init__(self):
        self.kept = 0
        self.skipped = 0
        self.duplicates = 0
        self.reasons = HashTable()

    def bump(self, reason):
        self.reasons.put(reason, self.reasons.get(reason, 0) + 1)
        self.skipped += 1

    def reason_items(self):
        return self.reasons.items()


def data_file():
    root = Path(__file__).resolve().parents[1]
    folder = root / "data"
    for name in ("CPdescarga.txt", "sepomex.txt", "sepomex.csv"):
        candidate = folder / name
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"No catalog in {folder}. Download instructions are in the README."
    )


def load_records(path, limit=None, columns=None):
    path = Path(path)
    raw = path.read_bytes()
    if raw[:2] == b"PK":
        raise CatalogFormatError(
            "This file is a zip or xlsx. Export the sheet as UTF-8 CSV or "
            "pipe-separated TXT and load that file."
        )
    stripped = raw.lstrip()
    if stripped[:5].lower().startswith(b"<?xml") or stripped[:6].lower().startswith(b"<html"):
        raise CatalogFormatError(
            "This file is XML or HTML. Save the table as pipe-separated TXT "
            "or CSV and load that file."
        )
    text = _decode(raw)
    layout = DEFAULT_COLUMNS if columns is None else columns
    records = DynamicArray()
    report = LoadReport()
    # Full catalog is ~160k rows. Start large enough that a normal load
    # does not spend its time rehashing; a short sample still starts small.
    seen_cap = 16 if limit is not None and limit < 32 else (limit or 1 << 18) * 2
    seen = HashTable(capacity=seen_cap)
    for line in text.splitlines():
        if limit is not None and report.kept >= limit:
            break
        if not line.strip():
            continue
        fields = [_unquote(part) for part in _split_row(line)]
        record = _record_from(fields, len(records), layout, report, seen)
        if record is None:
            continue
        records.append(record)
        report.kept += 1
    return records, report


def _decode(raw):
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _split_row(line):
    if "|" in line:
        return line.split("|")
    if "\t" in line:
        return line.split("\t")
    if line.count(";") >= 4:
        return line.split(";")
    if line.count(",") >= 4:
        return line.split(",")
    return [line]


def _unquote(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1].strip()
    return text


def _take(fields, layout, name):
    index = layout.get(name)
    if index is None or index >= len(fields):
        return ""
    return fields[index].strip()


def _record_from(fields, idx, layout, report, seen):
    needed = max(layout["codigo"], layout["asentamiento"], layout["municipio"], layout["estado"])
    if len(fields) <= needed:
        report.bump("too_few_columns")
        return None
    raw_code = _take(fields, layout, "codigo").replace(" ", "")
    if not raw_code.isdigit() or not (1 <= len(raw_code) <= 5):
        report.bump("bad_code")
        return None
    codigo = raw_code.zfill(5)
    asentamiento = _take(fields, layout, "asentamiento")
    municipio = _take(fields, layout, "municipio")
    estado = _take(fields, layout, "estado")
    if not asentamiento or not municipio or not estado:
        report.bump("missing_name")
        return None
    name_key = normalize(asentamiento)
    muni_key = municipality_key(estado, municipio)
    identity = codigo + "|" + name_key + "|" + muni_key
    if seen.contains(identity):
        report.duplicates += 1
        report.bump("duplicate")
        return None
    seen.put(identity, True)
    return PostalRecord(
        idx=idx,
        codigo=codigo,
        asentamiento=asentamiento,
        tipo=_take(fields, layout, "tipo"),
        municipio=municipio,
        estado=estado,
        ciudad=_take(fields, layout, "ciudad"),
        zona=_take(fields, layout, "zona"),
        name_key=name_key,
        muni_key=muni_key,
    )
