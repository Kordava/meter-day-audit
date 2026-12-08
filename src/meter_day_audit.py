"""Validate one Madrid meter day before exporting quarter-hour UTC readings."""

import argparse
import csv
import sys
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

STEP = timedelta(minutes=15)


def read_day(day, source):
    """Check the complete numbered grid and return readings in UTC order."""
    madrid = ZoneInfo("Europe/Madrid")
    start = datetime.combine(day, time.min, madrid).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time.min, madrid).astimezone(UTC)
    count, remainder = divmod(end - start, STEP)
    if remainder:
        raise ValueError("the day does not fit a 15-minute grid")

    reader = csv.reader(source, strict=True)
    if next(reader, None) != ["interval", "reading"]:
        raise ValueError("expected CSV header: interval,reading")
    readings = {}
    for row in reader:
        if len(row) != 2:
            raise ValueError(f"line {reader.line_num}: expected two columns")
        label, reading = row
        interval = int(label)
        if not 1 <= interval <= count:
            raise ValueError(f"interval {interval} outside 1–{count}")
        if interval in readings:
            raise ValueError(f"duplicate interval {interval}")
        try:
            if not Decimal(reading).is_finite():
                raise ValueError(f"line {reader.line_num}: reading must be finite")
        except InvalidOperation as error:
            raise ValueError(f"line {reader.line_num}: invalid reading") from error
        readings[interval] = reading
    missing = sorted(set(range(1, count + 1)) - readings.keys())
    if missing:
        raise ValueError(f"missing intervals: {', '.join(map(str, missing))}")
    return [
        (number, (start + (number - 1) * STEP).isoformat(), readings[number])
        for number in range(1, count + 1)
    ]


def main():
    """Export a validated daily CSV with UTC timestamps."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("date", type=date.fromisoformat)
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args()
    try:
        with args.csv_file.open(encoding="utf-8", newline="") as source:
            rows = read_day(args.date, source)
    except (OSError, ValueError, csv.Error, ZoneInfoNotFoundError, OverflowError) as error:
        parser.error(str(error))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("interval", "timestamp_utc", "reading"))
    writer.writerows(rows)
