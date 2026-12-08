"""Check the installed meter audit against three Madrid day lengths."""

import csv
import io
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


def audit(day, labels):
    """Write a synthetic numbered input and run the installed command."""
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "meter.csv"
        source.write_text("interval,reading\n" + "".join(f"{n},{n * 10}\n" for n in labels))
        return subprocess.run(
            ["meter-day-audit", day, str(source)], capture_output=True, text=True, timeout=5,
        )


class MeterTests(unittest.TestCase):
    """Verify UTC grids and whole-file rejection."""

    def test_three_day_lengths(self):
        """Map every reading to a unique UTC quarter hour across all three day shapes."""
        cases = [
            ("2026-04-01", 96, "2026-03-31T22:00:00+00:00", "2026-04-01T21:45:00+00:00"),
            ("2026-03-29", 92, "2026-03-28T23:00:00+00:00", "2026-03-29T21:45:00+00:00"),
            ("2025-10-26", 100, "2025-10-25T22:00:00+00:00", "2025-10-26T22:45:00+00:00"),
        ]
        for day, count, first, last in cases:
            with self.subTest(day=day):
                result = audit(day, range(count, 0, -1))
                self.assertEqual(result.returncode, 0, result.stderr)
                rows = list(csv.DictReader(io.StringIO(result.stdout)))
                self.assertEqual(len(rows), count)
                self.assertEqual((rows[0]["timestamp_utc"], rows[-1]["timestamp_utc"]), (first, last))
                self.assertEqual([row["reading"] for row in rows], [str(10 * n) for n in range(1, count + 1)])
                times = [datetime.fromisoformat(row["timestamp_utc"]) for row in rows]
                self.assertEqual({b - a for a, b in zip(times, times[1:])}, {timedelta(minutes=15)})
                if count == 100:
                    madrid = ZoneInfo("Europe/Madrid")
                    folds = [value.astimezone(madrid) for value in times if value.astimezone(madrid).hour == 2]
                    self.assertEqual([value.minute for value in folds], [0, 15, 30, 45] * 2)
                    self.assertEqual([value.fold for value in folds], [0] * 4 + [1] * 4)

    def test_duplicate_replaces_the_missing_interval(self):
        """Reject a duplicate even when the file contains the expected total count."""
        result = audit("2026-04-01", [*range(1, 96), 95])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate interval 95", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_missing_interval(self):
        """Report an incomplete file before emitting any rows."""
        result = audit("2026-03-29", range(1, 92))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing intervals: 92", result.stderr)
        self.assertEqual(result.stdout, "")
