# Meter Day Audit

A meter operator can check a Madrid daily meter file and give every 15-minute reading a unique UTC timestamp. The synthetic 2025-10-26 file has 100 numbered readings across the repeated local hour.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. The demo requires the system IANA Europe/Madrid timezone data (verified with tzdata 2026f). The build interpreter needs setuptools 68 or newer. The installed command uses only the Python standard library.

Open Bash in the checkout root and install a wheel into a temporary environment. The commands below run the installed CLI from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
python "$PROJECT/examples/make_readings.py" 100 > meter.csv
meter-day-audit 2025-10-26 meter.csv > utc.csv
test "$(wc -l < utc.csv)" -eq 101
test "$(sed -n '10p;14p' utc.csv)" = "$(printf '%s\n' '9,2025-10-26T00:00:00+00:00,90' '13,2025-10-26T01:00:00+00:00,130')"
sed -n '10p;14p' utc.csv
```

The input header is `interval,reading`. Ordinals start at one, and the reading spelling is preserved. The two printed rows are both local 02:00. The full suite also checks the normal 96-slot day and the spring 92-slot day, with all UTC timestamps 15 minutes apart.

## Engineering decision

A fixed 96-slot template drops valid autumn readings and overcounts the spring day. Convert local midnight and the next local midnight to UTC, then walk the elapsed range in 15-minute steps. Validate the entire set of ordinals before writing any rows so that a duplicate cannot hide a missing interval.

See the [implementation](src/meter_day_audit.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
