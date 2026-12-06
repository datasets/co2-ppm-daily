<a className="gh-badge" href="https://datahub.io/core/co2-ppm-daily"><img src="https://badgen.net/badge/icon/View%20on%20datahub.io/orange?icon=https://datahub.io/datahub-cube-badge-icon.svg&label&scale=1.25" alt="badge" /></a>

Daily atmospheric CO2 at Mauna Loa Observatory, Hawaii, 1958 to present: the daily baseline values of the [Scripps CO2 Program](https://scrippsco2.ucsd.edu/) in situ record (the Keeling Curve), on the Scripps 12 calibration scale. Days with no baseline value are omitted.


### Preparation

To regenerate the data, run from the repo root:

```
python scripts/co2-ppm-daily-flow.py
```

The flow script fails (and leaves the data untouched) if the source returns an HTTP error or something that is not the Scripps file. The shared data gate (`upkeep.gate` and the field constraints in `datapackage.json`) checks the CSV before the weekly GitHub Action commits it: header, unique dates that do not go backwards or into the future, values in a plausible range, and no big drop in rows compared with the last commit. A failure turns the run red and nothing is committed. A monthly `keepalive` workflow stops GitHub disabling the weekly job after 60 days without a commit.

### Data

Data is sourced from the Scripps CO2 Program, Scripps Institution of Oceanography (UC San Diego): https://keelinglabsites.ucsd.edu/websitedataco2/daily_in_situ_co2_mlo.csv, linked from the [Mauna Loa station record page](https://scrippsco2.ucsd.edu/data/atmospheric-co2-data/sampling-station-records/mauna-loa-observatory-hawaii/). Scripps moved the file there in 2025 from its old address (`scrippsco2.ucsd.edu/assets/data/atmospheric/stations/in_situ_co2/daily/daily_in_situ_co2_mlo.csv`, now 404); it is the same series, and all history up to August 2025 is unchanged.

Output file is located in: `data/co2-ppm-daily.csv`

Value represents Mole fraction reported in units of micromol mol-1 (10-6 mol per mol of dry air); equivalent to ppm (parts per million).

## License

### ODC-PDDL-1.0

This Data Package is made available under the Public Domain Dedication and License v1.0 whose full text can be found at: http://www.opendatacommons.org/licenses/pddl/1.0/

### Notes

The [terms of use][gmd] of the source dataset list three specific restrictions on public use of these data:

> The information on government servers are in the public domain, unless specifically annotated otherwise, and may be used freely by the public so long as you do not 1) claim it is your own (e.g. by claiming copyright for NOAA information – see next paragraph), 2) use it in a manner that implies an endorsement or affiliation with NOAA, or 3) modify it in content and then present it as official government material.[*][gmd]

[ccgg-trends]: http://www.esrl.noaa.gov/gmd/ccgg/trends/index.html
[gmd]: http://www.esrl.noaa.gov/gmd/about/disclaimer.html
