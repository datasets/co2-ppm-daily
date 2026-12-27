<a className="gh-badge" href="https://datahub.io/core/co2-ppm-daily"><img src="https://badgen.net/badge/icon/View%20on%20datahub.io/orange?icon=https://datahub.io/datahub-cube-badge-icon.svg&label&scale=1.25" alt="badge" /></a>

The last day with less than 400 parts per million of carbon dioxide in the air over Hawaii was 29 August 2016. Daily atmospheric CO2 at Mauna Loa Observatory, Hawaii, 1958 to present: the daily baseline values of the [Scripps CO2 Program](https://scrippsco2.ucsd.edu/) in situ record (the Keeling Curve), on the Scripps 12 calibration scale. Days with no baseline value are omitted. The 68 readings from 14 December 2022 to 5 March 2023 were taken at the nearby Maunakea Observatory.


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

The Scripps CO2 Program publishes its data under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/). Credit the Scripps Institution of Oceanography at UC San Diego. Its terms are on the [Mauna Loa station record page](https://scrippsco2.ucsd.edu/data/atmospheric-co2-data/sampling-station-records/mauna-loa-observatory-hawaii/).
