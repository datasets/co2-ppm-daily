"""Fetch the Scripps daily in situ CO2 record for Mauna Loa and write data/co2-ppm-daily.csv.

Source (linked from the Scripps CO2 Program's Mauna Loa station page,
https://scrippsco2.ucsd.edu/data/atmospheric-co2-data/sampling-station-records/mauna-loa-observatory-hawaii/):
    https://keelinglabsites.ucsd.edu/websitedataco2/daily_in_situ_co2_mlo.csv

Data looks like ...
% Daily baseline values on the 12 scale
% Created 21-Oct-2026 14:15:43
%
% Yr    - Year
% Mn    - Month
% Dy    - Day
% CO2   - CO2 baseline value
% NB    - Number of hourly averages in the baseline
% scale - Calibration scale code
% sta   - Sampling station. Occasional samples have been recorded at the Maunakea Observatory (mko)
%
% Yr, Mn, Dy,    CO2, NB, scale, sta
1958, 01, 01,    NaN,  0, 12.0, mlo

Fails (non-zero exit, output file untouched) on any HTTP error or on a
response that does not look like this file, so a broken source never
overwrites good data.
"""
import csv
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

SOURCE_URL = 'https://keelinglabsites.ucsd.edu/websitedataco2/daily_in_situ_co2_mlo.csv'
OUTPUT = 'data/co2-ppm-daily.csv'
PACKAGE = 'datapackage.json'
USER_AGENT = 'datahub-commons-refresh/1.0 (+https://github.com/datasets/co2-ppm-daily)'
ATTEMPTS = 5
# The record is on the Scripps 12 calibration scale, measured at Mauna Loa (mlo),
# with occasional days at the nearby Maunakea Observatory (mko), as Scripps notes.
EXPECTED_SCALE = '12.0'
EXPECTED_STATIONS = {'mlo', 'mko'}


def fetch(url):
    """GET url, retrying with backoff on network errors and 429/5xx; raise on other HTTP errors."""
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
        if attempt == ATTEMPTS:
            raise err
        wait = 30 * attempt
        print(f'fetch attempt {attempt} failed ({err}); retrying in {wait}s', file=sys.stderr)
        time.sleep(wait)


def parse(text):
    """Return [(iso_date, value_str)] for days with a value. Raise ValueError if the text is not the expected file."""
    lines = text.splitlines()
    if not any(l.startswith('% Yr, Mn, Dy,') and 'CO2' in l for l in lines):
        raise ValueError('source does not look like the Scripps daily CO2 file (column header line not found)')
    rows = []
    for n, line in enumerate(lines, start=1):
        if not line.strip() or line.startswith('%'):
            continue
        parts = [p.strip() for p in line.split(',')]
        if len(parts) != 7:
            raise ValueError(f'line {n}: expected 7 fields (Yr, Mn, Dy, CO2, NB, scale, sta): {line!r}')
        if parts[5] != EXPECTED_SCALE or parts[6] not in EXPECTED_STATIONS:
            raise ValueError(f'line {n}: unexpected scale/station {parts[5]!r}/{parts[6]!r}: {line!r}')
        date = datetime.date(int(parts[0]), int(parts[1]), int(parts[2])).isoformat()
        value = parts[3]
        if value.lower() == 'nan':
            continue
        float(value)  # raises ValueError if not a number
        rows.append((date, value))
    if not rows:
        raise ValueError('source has no data rows')
    return rows


def update_package_stats(n_rows):
    """Keep the package-level bytes / count_of_rows / hash (md5 of the CSV) in step with the data."""
    with open(PACKAGE) as f:
        pkg = json.load(f)
    with open(OUTPUT, 'rb') as f:
        pkg['hash'] = hashlib.md5(f.read()).hexdigest()
    pkg['bytes'] = os.path.getsize(OUTPUT)
    pkg['count_of_rows'] = n_rows
    with open(PACKAGE, 'w') as f:
        json.dump(pkg, f, indent=2)
        f.write('\n')


def main():
    rows = parse(fetch(SOURCE_URL))
    with open(OUTPUT, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['date', 'value'])
        writer.writerows(rows)
    update_package_stats(len(rows))
    print(f'wrote {len(rows)} rows to {OUTPUT}, {rows[0][0]} to {rows[-1][0]}')


if __name__ == '__main__':
    main()
