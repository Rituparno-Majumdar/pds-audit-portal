"""cli.py — Command-line interface for pds-audit-portal."""
import argparse
import sys

from .parser import parse_csv
from .auditor import run_audit


def main():
    parser = argparse.ArgumentParser(
        prog="pds-audit",
        description="🌾 PDS Audit Portal — Ration Card Anomaly Detection Engine"
    )
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run audit on a CSV file")
    run_parser.add_argument("--file", required=True, help="Path to the CSV file")
    run_parser.add_argument("--output", default="-", help="Output file path (default: stdout)")
    run_parser.add_argument("--json", action="store_true", help="Output in JSON format")

    args = parser.parse_args()
    if args.command == "run":
        try:
            records = parse_csv(args.file)
        except FileNotFoundError:
            print(f"Error: File not found: {args.file}", file=sys.stderr)
            sys.exit(1)

        result = run_audit(records)

        if args.json:
            import json
            import dataclasses

            def default(o):
                if dataclasses.is_dataclass(o):
                    return dataclasses.asdict(o)
                return str(o)

            output = json.dumps({
                "total_records": result.total_records,
                "active_records": result.active_records,
                "cancelled_records": result.cancelled_records,
                "duplicates": result.duplicate_card_ids,
                "allocation_anomalies": [dataclasses.asdict(a) for a in result.allocation_anomalies],
                "zero_allocation": [dataclasses.asdict(a) for a in result.zero_allocation_cards],
                "family_anomalies": [dataclasses.asdict(a) for a in result.family_size_anomalies],
                "high_cancellation_villages": result.high_cancellation_villages,
            }, default=default, indent=2)
        else:
            output = result.report()

        if args.output == "-":
            print(output)
        else:
            with open(args.output, "w") as f:
                f.write(output)
            print(f"Report written to: {args.output}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
