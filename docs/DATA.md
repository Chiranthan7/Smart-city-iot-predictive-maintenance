# Data

## Availability

The raw sensor data comes from the LoRaWAN sensor platform of the City of Hildesheim and was provided for the Smart City
Future Hackathon (November 2026). **It is confidential.** It is not included in this repository, not even as a sample,
and is never committed. No synthetic or fabricated sensor data is used anywhere in this project: every result, table and
model was produced from the original data.

## What the repository contains

These folders are outputs of the pipeline, not the raw exports:

| Folder | Content |
|---|---|
| `appdata/` | Prepared tables the web app serves: hourly status snapshots, device list with positions, daily series, outages, anomalies, battery assessment, gateway activity, incidents and dry-run e-mails |
| `models/` | Trained risk models (joblib), Kaplan–Meier tables, warning thresholds and metadata (`meta.json`) |
| `replay_results/` | Evaluation of the hour-by-hour replay and example alert e-mails |
| `docs/*.json` | Evaluation results of Module 1 |

## What can be reproduced without the raw data

| Task | Without the raw data | With authorized access to the raw data |
|---|---|---|
| Run the web app on the full history (`python -m hsm.cli app --data appdata`) | yes | yes |
| Unit tests, alert and e-mail logic, web-app API tests | yes | yes |
| Data pipeline (bronze → silver → gold) | no | yes |
| Model training, evaluation and the replay | no | yes |
| Causality and reproducibility tests (rebuild with and without a cutoff date, compare) | skipped with a reason | yes |

The results in the README and in `docs/SYSTEM.md` were computed on the full original data. They cannot be recomputed from
this repository alone; the evaluation outputs are included so they can be inspected.

## Raw files the pipeline reads (for authorized users)

Four CSV files from the city's platform, in one folder outside this repository (the default test folder `raw/` is ignored
by git):

| File | Content | Columns read by the pipeline |
|---|---|---|
| `devices_raw.csv` | Device and radio stream | `time_index`, `entity_id`, `devicemodel`, `devicestate`, `rssi`, `snr`, `batteryvoltage`, `batterylevel`, `batteryremainingdays`, `temperature`, `location` |
| `bodenfeuchte_raw.csv` | Soil-sensor stream | `time_index`, `entity_id`, `device_eui`, `device_timestamp`, `soilmoisturevwc`, `soilmoisturevwc10cm/30cm/45cm`, `soilmoistureec`, `soilmoisturegwc`, `soilmoisturerawfreq`, `soilcapacitance10cm/30cm/45cm`, `soiltemperature`, `soiltemperature10cm/30cm/45cm`, `airtemperature`, `fieldcapacity`, `usablefieldcapacity`, `wiltingpoint`, `saturationpointovershot`, `batteryvoltage`, `rssi`, `location`, `__original_ngsi_entity__` (failed backend inserts) |
| `weather_raw.csv` | Weather-station stream | `time_index`, `entity_id`, `device_eui`, `name`, `temperature`, `airtemperaturetsa`, `feelsliketemperature`, `relativehumidity`, `atmosphericpressure`, `precipitation`, `windspeed`, `gustspeed`, `winddirection`, `solarradiation`, `minimumsolarradiation`, `maximumsolarradiation`, `location` |
| `*Gateway_Standorte.csv` | Official gateway locations | `name`, `lat`, `long` |

Format: CSV with a header row, quoted fields; `time_index` in UTC as `YYYY-MM-DD HH:MM:SS.ffffff`. The bronze layer
(`hsm/bronze.py`) keeps every row verbatim and records each file's SHA-256 in `manifest.json`, so a rebuild can be checked
against the original inputs. How each column is typed, flagged and used is defined in `hsm/silver.py`.

## Running the pipeline with authorized access

```bash
python -m hsm.cli build-foundation --raw <folder with the four files> --out foundation
python -m hsm.cli analyse  --foundation foundation
python -m hsm.cli replay   --foundation foundation --out replay
python -m hsm.cli prepare  --foundation foundation --replay replay --out appdata
FOUNDATION=foundation RAW=<folder with the four files> HSM_REPLAY=replay pytest -q tests   # full test suite
```

Keep `foundation/`, `replay/` and the raw folder outside version control (`foundation/`, `replay/` and `raw/` are in
`.gitignore`).
