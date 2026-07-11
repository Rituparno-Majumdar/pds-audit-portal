# PDS Audit Portal

<div align="center">

![NFSA](https://img.shields.io/badge/NFSA-2013-2ea043?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-388bfd?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-Passing-2ea043?style=for-the-badge)

**An automated audit engine to detect anomalies in India's Public Distribution System (PDS) ration card datasets — identifying duplicates, allocation shortfalls, and suspicious cancellation patterns.**

[📊 Features](#features) · [🚀 Quickstart](#quickstart) · [🔍 Audit Logic](#audit-logic) · [🤝 Contributing](#contributing)

</div>

---

## 📊 Overview

The National Food Security Act (NFSA), 2013 mandates grain allocations to millions of beneficiaries through state PDS networks. However, errors persist — duplicate card IDs, families receiving zero grain, and sudden mass deletions in specific villages remain common problems that undermine food security.

This tool ingests raw district PDS CSV/HTML data and runs an automated anomaly audit.

---

## ✨ Features

| Feature | Description |
|:---|:---|
| 🔍 **Duplicate Detection** | Flags card IDs appearing more than once |
| 📉 **Allocation Anomaly** | Detects over-allocation and under-allocation per person |
| 🚫 **Zero-Allocation Audit** | Identifies active cards with 0 kg grain recorded |
| 👨‍👩‍👧‍👦 **Family Size Check** | Flags impossible or suspicious family member counts |
| 🏘️ **Cancellation Hotspot** | Identifies villages with >30% card cancellation rates |
| 📋 **Plain Text Reports** | Structured anomaly reports printable for district officers |
| 🔧 **JSON Output** | Machine-readable audit JSON for downstream dashboards |

---

## 🚀 Quickstart

```bash
git clone https://github.com/Rituparno-Majumdar/pds-audit-portal.git
cd pds-audit-portal
pip install -e ".[dev]"
```

**Run an audit:**
```bash
pds-audit run --file district_data.csv
```

**Output as JSON:**
```bash
pds-audit run --file district_data.csv --json --output audit_report.json
```

**Expected CSV format:**
```csv
card_id,holder_name,district,block,village,family_size,monthly_allocation_kg,card_type,status
C001,Ramu Sahu,Koraput,Boipariguda,Rangamatia,4,20.0,PHH,active
```

---

## 🔍 Audit Logic

```
Records Input (CSV / HTML)
    │
    ├── Duplicate Card ID Check   → flag cards with same ID
    ├── Allocation Anomaly Check  → per-person grain vs NFSA norm
    │     ├── PHH: 5 kg/person/month
    │     ├── AAY: 35 kg/family/month
    │     └── NPHH: 3 kg/person/month
    ├── Zero Allocation Check     → active cards with 0 kg
    ├── Family Size Sanity        → invalid or unrealistic sizes
    └── Cancellation Hotspot      → villages with >30% cancel rate
          │
          └── AuditResult → Plain text report / JSON
```

---

## 🗂️ Project Structure

```
pds-audit-portal/
├── pds_audit/
│   ├── __init__.py      — Package exports
│   ├── parser.py        — CSV + HTML table parsers
│   ├── auditor.py       — Anomaly detection engine
│   └── cli.py           — Command-line interface
├── tests/
│   └── test_auditor.py  — 7 unit tests
├── pyproject.toml
└── README.md
```

---

## 🤝 Contributing

Contributions are welcome — especially state-specific parsers for Odisha (Aahar), UP (FCS), and Maharashtra (MahaFood) portals.

---

## 📄 License

MIT License © [Rituparno Majumdar](https://github.com/Rituparno-Majumdar)
