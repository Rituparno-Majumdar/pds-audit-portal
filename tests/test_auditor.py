"""Tests for pds_audit.auditor module."""
import pytest
from pds_audit.parser import parse_csv_string, PDSRecord
from pds_audit.auditor import run_audit


SAMPLE_CSV = """card_id,holder_name,district,block,village,family_size,monthly_allocation_kg,card_type,status
C001,Ramu Sahu,Koraput,Boipariguda,Rangamatia,4,20.0,PHH,active
C002,Sita Devi,Koraput,Boipariguda,Rangamatia,3,15.0,PHH,active
C003,Mohan Lal,Koraput,Kundra,Kamalpur,2,10.0,PHH,active
C001,Duplicate Entry,Koraput,Kundra,Kamalpur,2,10.0,PHH,active
C004,Zero Alloc,Koraput,Kundra,Kamalpur,3,0.0,PHH,active
C005,Cancelled User,Koraput,Boipariguda,Rangamatia,5,25.0,AAY,cancelled
C006,Also Cancelled,Koraput,Boipariguda,Rangamatia,4,20.0,PHH,cancelled
C007,Third Cancelled,Koraput,Boipariguda,Rangamatia,3,15.0,NPHH,cancelled
C008,Over Alloc,Koraput,Kundra,Kamalpur,2,40.0,PHH,active
"""


def get_records():
    return parse_csv_string(SAMPLE_CSV)


def test_total_records():
    records = get_records()
    result = run_audit(records)
    assert result.total_records == 9


def test_duplicate_detection():
    records = get_records()
    result = run_audit(records)
    assert len(result.duplicate_card_ids) == 1
    assert result.duplicate_card_ids[0]["card_id"] == "C001"
    assert result.duplicate_card_ids[0]["count"] == 2


def test_zero_allocation_detection():
    records = get_records()
    result = run_audit(records)
    zero_ids = [a.record.card_id for a in result.zero_allocation_cards]
    assert "C004" in zero_ids


def test_allocation_over_detection():
    records = get_records()
    result = run_audit(records)
    over_ids = [a.record.card_id for a in result.allocation_anomalies if a.anomaly_type == "OVER_ALLOCATION"]
    assert "C008" in over_ids


def test_cancelled_count():
    records = get_records()
    result = run_audit(records)
    assert result.cancelled_records == 3


def test_high_cancellation_village():
    records = get_records()
    result = run_audit(records)
    village_names = [v["village"] for v in result.high_cancellation_villages]
    assert "Rangamatia" in village_names


def test_report_output():
    records = get_records()
    result = run_audit(records)
    report = result.report()
    assert "ANOMALY REPORT" in report
    assert "Duplicate" in report or "DUPLICATES" in report
