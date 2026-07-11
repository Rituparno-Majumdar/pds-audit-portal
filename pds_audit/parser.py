"""parser.py — Parse PDS ration card allocation data from CSV and HTML sources."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import List, Optional


@dataclass
class PDSRecord:
    """Represents one ration card entry."""
    card_id: str
    holder_name: str
    district: str
    block: str
    village: str
    family_size: int
    monthly_allocation_kg: float
    card_type: str  # AAY, PHH, NPHH
    status: str = "active"
    raw: dict = field(default_factory=dict)


def _normalize_key(k: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", k.strip().lower())


def parse_csv(filepath: str) -> List[PDSRecord]:
    """Parse a CSV file with PDS ration card data."""
    records = []
    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            norm = {_normalize_key(k): v.strip() for k, v in row.items()}
            records.append(_dict_to_record(norm))
    return records


def parse_csv_string(text: str) -> List[PDSRecord]:
    """Parse a CSV string directly (used in tests)."""
    records = []
    reader = csv.DictReader(io.StringIO(text))
    for row in reader:
        norm = {_normalize_key(k): v.strip() for k, v in row.items()}
        records.append(_dict_to_record(norm))
    return records


def _dict_to_record(d: dict) -> PDSRecord:
    """Convert a normalized dict row to a PDSRecord."""
    card_id = d.get("card_id") or d.get("ration_card_no") or d.get("card_no") or ""
    name = d.get("holder_name") or d.get("name") or d.get("beneficiary_name") or ""
    district = d.get("district") or d.get("dist") or ""
    block = d.get("block") or d.get("tehsil") or ""
    village = d.get("village") or d.get("gram_panchayat") or ""
    try:
        family_size = int(d.get("family_size") or d.get("members") or 1)
    except ValueError:
        family_size = 1
    try:
        alloc = float(d.get("monthly_allocation_kg") or d.get("allocation_kg") or d.get("grain_kg") or 0)
    except ValueError:
        alloc = 0.0
    card_type = (d.get("card_type") or d.get("category") or "NPHH").strip().upper()
    status = (d.get("status") or "active").strip().lower()
    return PDSRecord(
        card_id=card_id, holder_name=name, district=district, block=block,
        village=village, family_size=family_size, monthly_allocation_kg=alloc,
        card_type=card_type, status=status, raw=d
    )


class _HTMLTableParser(HTMLParser):
    """Simple HTML table extractor."""
    def __init__(self):
        super().__init__()
        self.rows: List[List[str]] = []
        self._current_row: List[str] = []
        self._current_cell: str = ""
        self._in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag in ("tr",): self._current_row = []
        if tag in ("td", "th"): self._in_cell = True; self._current_cell = ""

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self._current_row.append(self._current_cell.strip())
            self._in_cell = False
        if tag == "tr" and self._current_row:
            self.rows.append(self._current_row)

    def handle_data(self, data):
        if self._in_cell:
            self._current_cell += data


def parse_html_table(html: str) -> List[PDSRecord]:
    """Parse the first table found in an HTML string into PDS records."""
    parser = _HTMLTableParser()
    parser.feed(html)
    rows = parser.rows
    if len(rows) < 2:
        return []
    headers = [_normalize_key(h) for h in rows[0]]
    records = []
    for row in rows[1:]:
        d = dict(zip(headers, row + [""] * max(0, len(headers) - len(row))))
        records.append(_dict_to_record(d))
    return records
