"""auditor.py — Audit engine for PDS ration card anomaly detection."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Any

from .parser import PDSRecord

# Expected grain per person per month (kg) per card type — as per NFSA 2013
EXPECTED_GRAIN: Dict[str, float] = {
    "AAY": 35.0 / 1,   # 35kg per family, not per person
    "PHH": 5.0,         # 5kg per person
    "NPHH": 3.0,        # 3kg per person (non-priority)
}


@dataclass
class AnomalyFlag:
    record: PDSRecord
    anomaly_type: str
    detail: str
    severity: str  # HIGH / MEDIUM / LOW


@dataclass
class AuditResult:
    total_records: int
    active_records: int
    cancelled_records: int
    duplicate_card_ids: List[Dict[str, Any]]
    allocation_anomalies: List[AnomalyFlag]
    zero_allocation_cards: List[AnomalyFlag]
    family_size_anomalies: List[AnomalyFlag]
    high_cancellation_villages: List[Dict[str, Any]]
    summary: Dict[str, Any] = field(default_factory=dict)

    def report(self) -> str:
        """Return a plain-text audit summary."""
        lines = [
            "=" * 60,
            "  PDS AUDIT PORTAL — ANOMALY REPORT",
            "=" * 60,
            f"  Total Records Scanned  : {self.total_records}",
            f"  Active Cards           : {self.active_records}",
            f"  Cancelled / Deleted    : {self.cancelled_records}",
            f"  Duplicate Card IDs     : {len(self.duplicate_card_ids)}",
            f"  Allocation Anomalies   : {len(self.allocation_anomalies)}",
            f"  Zero-Allocation Cards  : {len(self.zero_allocation_cards)}",
            f"  Family Size Anomalies  : {len(self.family_size_anomalies)}",
            f"  High-Cancellation Areas: {len(self.high_cancellation_villages)}",
            "-" * 60,
        ]
        if self.duplicate_card_ids:
            lines.append("  [DUPLICATES]")
            for d in self.duplicate_card_ids[:10]:
                lines.append(f"    Card ID: {d['card_id']} — {d['count']} records")
        if self.allocation_anomalies:
            lines.append("  [ALLOCATION ANOMALIES]")
            for a in self.allocation_anomalies[:10]:
                lines.append(f"    {a.record.card_id} ({a.record.holder_name}): {a.detail}")
        if self.high_cancellation_villages:
            lines.append("  [HIGH CANCELLATION AREAS]")
            for v in self.high_cancellation_villages[:10]:
                lines.append(f"    {v['village']} — {v['cancelled']}/{v['total']} cards cancelled ({v['pct']:.1f}%)")
        lines.append("=" * 60)
        return "\n".join(lines)


def run_audit(records: List[PDSRecord]) -> AuditResult:
    """Run the full audit pipeline on a list of PDS records."""
    # --- Duplicate detection ---
    seen_ids: Dict[str, List[PDSRecord]] = defaultdict(list)
    for r in records:
        if r.card_id:
            seen_ids[r.card_id].append(r)
    duplicates = [
        {"card_id": cid, "count": len(recs), "holders": [r.holder_name for r in recs]}
        for cid, recs in seen_ids.items() if len(recs) > 1
    ]

    # --- Active vs cancelled ---
    active = [r for r in records if r.status == "active"]
    cancelled = [r for r in records if r.status != "active"]

    # --- Allocation anomalies ---
    alloc_anomalies: List[AnomalyFlag] = []
    zero_alloc: List[AnomalyFlag] = []
    family_anomalies: List[AnomalyFlag] = []

    for r in active:
        if r.monthly_allocation_kg == 0:
            zero_alloc.append(AnomalyFlag(
                record=r, anomaly_type="ZERO_ALLOCATION",
                detail=f"Active card with 0 kg allocation (type: {r.card_type})",
                severity="HIGH"
            ))
            continue

        # Check per-person allocation
        if r.family_size > 0 and r.card_type in ("PHH", "NPHH"):
            per_person = r.monthly_allocation_kg / r.family_size
            expected = EXPECTED_GRAIN.get(r.card_type, 5.0)
            if per_person > expected * 1.5:
                alloc_anomalies.append(AnomalyFlag(
                    record=r, anomaly_type="OVER_ALLOCATION",
                    detail=f"{per_person:.1f}kg/person vs expected {expected}kg — possible data error",
                    severity="MEDIUM"
                ))
            elif per_person < expected * 0.5:
                alloc_anomalies.append(AnomalyFlag(
                    record=r, anomaly_type="UNDER_ALLOCATION",
                    detail=f"{per_person:.1f}kg/person vs expected {expected}kg — shortfall detected",
                    severity="HIGH"
                ))

        # Family size sanity
        if r.family_size <= 0:
            family_anomalies.append(AnomalyFlag(
                record=r, anomaly_type="INVALID_FAMILY_SIZE",
                detail=f"Family size recorded as {r.family_size}",
                severity="MEDIUM"
            ))
        elif r.family_size > 20:
            family_anomalies.append(AnomalyFlag(
                record=r, anomaly_type="SUSPICIOUS_FAMILY_SIZE",
                detail=f"Unusually large family size: {r.family_size} members",
                severity="LOW"
            ))

    # --- High-cancellation village detection ---
    village_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "cancelled": 0})
    for r in records:
        key = r.village or r.block or "Unknown"
        village_stats[key]["total"] += 1
        if r.status != "active":
            village_stats[key]["cancelled"] += 1
    high_cancel = [
        {"village": v, "total": s["total"], "cancelled": s["cancelled"],
         "pct": 100 * s["cancelled"] / s["total"]}
        for v, s in village_stats.items()
        if s["total"] >= 5 and s["cancelled"] / s["total"] >= 0.30
    ]
    high_cancel.sort(key=lambda x: x["pct"], reverse=True)

    return AuditResult(
        total_records=len(records),
        active_records=len(active),
        cancelled_records=len(cancelled),
        duplicate_card_ids=duplicates,
        allocation_anomalies=alloc_anomalies,
        zero_allocation_cards=zero_alloc,
        family_size_anomalies=family_anomalies,
        high_cancellation_villages=high_cancel,
    )
