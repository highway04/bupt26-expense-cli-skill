import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path


def parse_date(value):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("date must be a valid YYYY-MM-DD")


def parse_month(value):
    if re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) and 1 <= int(value[:4]) <= 9999:
        return value
    raise argparse.ArgumentTypeError("month must be a valid YYYY-MM")


def parse_amount(value):
    if not re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,2})?", value):
        raise argparse.ArgumentTypeError("amount must be positive with up to two decimal places")
    amount = Decimal(value)
    if amount <= 0:
        raise argparse.ArgumentTypeError("amount must be positive")
    return format(amount, ".2f")


def read_entries(path):
    try:
        with path.open(encoding="utf-8") as source:
            entries = json.load(source)
    except FileNotFoundError:
        return []
    if not isinstance(entries, list):
        raise ValueError("ledger must contain a JSON array")
    return entries


def write_entries(path, entries):
    # Keep the previous ledger intact if serialization or replacement fails.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as destination:
        temporary_path = Path(destination.name)
        try:
            json.dump(entries, destination, ensure_ascii=False, indent=2)
            destination.write("\n")
            destination.close()
            os.replace(temporary_path, path)
        finally:
            destination.close()
            temporary_path.unlink(missing_ok=True)


def add_entry(args):
    entries = read_entries(args.data)
    entries.append({
        "date": args.date,
        "amount": args.amount,
        "category": args.category,
        "note": args.note,
    })
    write_entries(args.data, entries)


def list_entries(args):
    print(json.dumps(read_entries(args.data), ensure_ascii=False, indent=2))


def entries_for_month(entries, month):
    return [entry for entry in entries if entry.get("date", "")[:7] == month]


def summarize_month(args):
    entries = entries_for_month(read_entries(args.data), args.month)
    total = sum((Decimal(entry["amount"]) for entry in entries), Decimal("0.00"))
    print(format(total, ".2f"))


def main():
    parser = argparse.ArgumentParser(description="Record and inspect personal expenses.")
    parser.add_argument("--data", required=True, type=Path, help="path to the JSON ledger")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="record an expense")
    add.add_argument("--date", required=True, type=parse_date)
    add.add_argument("--amount", required=True, type=parse_amount)
    add.add_argument("--category", required=True)
    add.add_argument("--note", default="")
    add.set_defaults(handler=add_entry)

    listing = commands.add_parser("list", help="print entries in their recorded order")
    listing.set_defaults(handler=list_entries)

    summary = commands.add_parser("summary", help="sum expenses for a month")
    summary.add_argument("--month", required=True, type=parse_month)
    summary.set_defaults(handler=summarize_month)

    args = parser.parse_args()
    try:
        args.handler(args)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
