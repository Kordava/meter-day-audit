"""Generate numbered synthetic meter readings for a demo day."""

import csv
import sys


def main():
    """Write a requested number of readings to stdout."""
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("interval", "reading"))
    for number in range(1, int(sys.argv[1]) + 1):
        writer.writerow((number, number * 10))


if __name__ == "__main__":
    main()
