# Smart City IoT Predictive Maintenance

[![tests](https://github.com/Chiranthan7/Smart-city-iot-predictive-maintenance/actions/workflows/tests.yml/badge.svg)](https://github.com/Chiranthan7/Smart-city-iot-predictive-maintenance/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)

**Smart Sensor Monitoring Hildesheim: predictive maintenance and network-reliability monitoring for the LoRaWAN sensor network of the City of Hildesheim**
(157 sensors of 9 device families, 10 gateways, April–November 2026). Built by a team of two during the Smart City Future Hackathon, Hildesheim, November 2026.

**Live demo:** https://hildesheim-sensor-monitoring.onrender.com (free hosting: the first visit can take about a minute to wake up)

The system turns raw sensor exports into an operator tool: it detects when a sensor stops delivering data, separates sensor,
gateway and backend (storage) faults, forecasts outages, checks measurement plausibility against manufacturer specifications,
sends e-mail alerts and shows everything on an interactive map with plain-language repair guidance.

![Live map of the Hildesheim sensor network: sensors coloured by status, gateways with their names](docs/images/map.jpg)
*Live map at 17 Nov 2026, 11:00: every sensor at its GPS position, coloured by status (red: action needed, yellow:
attention soon, green: working fine), with the LoRaWAN gateways that receive its messages. Base map © BKG (2026), dl-de/by-2-0.*

| Priority list for repair staff | Prediction quality, explained for operators |
|---|---|
| ![Priority list](docs/images/priority_list.png) | ![Prediction quality](docs/images/predictions_tab.png) |

## Team and my role

Built at the Smart City Future Hackathon (Hildesheim, November 2026) by a team of two: **Chiranthan Gowda** and **Puneeth**.

My part (Chiranthan):
- **Data pipeline:** bronze/silver/gold layers, validation against manufacturer specifications, availability measures and
  outage declaration (`hsm/bronze.py`, `hsm/silver.py`, `hsm/uplinks.py`, `hsm/schedule.py`, `hsm/outages.py`)
- **Models:** outage forecasting with model selection on validation months, gateway, battery and anomaly analysis
  (`hsm/m1/`, `hsm/risk.py`, `hsm/gateway.py`, `hsm/battery.py`, `hsm/anomaly.py`)
- **Web server:** the Flask API behind the map and its deployment with Docker on Render (`hsm/webapp/`, `Dockerfile`)
- **Idea for the network-improvement feature:** placing a new gateway where it gives weak-signal sensors a better or
  backup link, with an automatic best-spot search (the "Improve network" tab; method in [`docs/NETWORK.md`](docs/NETWORK.md))

Development was AI-assisted, with Claude as a pair programmer, which is why the commit history shows Claude as the author.

## What it does

| Area | What is implemented | Code |
|---|---|---|
| Data engineering | Bronze → silver → gold layers built from the raw CSV exports; every raw row kept and traceable (`raw_row_id`); duplicates and failed backend inserts flagged instead of deleted; validation against manufacturer ranges; run manifest with input/code SHA-256 hashes | `hsm/bronze.py`, `hsm/silver.py`, `hsm/uplinks.py`, `hsm/schedule.py`, `hsm/outages.py` |
| Availability & outage detection | Slot-based availability KPIs (service, valid data, reception, mode-aware); causal outage declaration with per-device 2-state hidden Markov models refitted weekly | `hsm/outages.py`, `hsm/m1/` |
| Forecasting | Per-family model choice on validation months (Poisson / gamma-Poisson baselines, logistic regression, histogram gradient boosting, Kaplan–Meier survival), evaluated on later, unseen months | `hsm/risk.py`, `hsm/m1/models.py` |
| Network analysis | Gateway activity monitoring, sensor→gateway dependencies from measured radio links, single points of failure, a "what-if" gateway placement tool | `hsm/gateway.py`, `hsm/network.py`, `hsm/webapp/static/network.js` |
| Measurement quality | Battery trend assessment, stuck/frozen values, CUSUM bias detection evaluated with injected faults | `hsm/battery.py`, `hsm/anomaly.py` |
| Operations | Rule-based diagnosis and priority, e-mail alerts (dry run by default), hour-by-hour historical replay that uses only information available at each hour | `hsm/system.py`, `hsm/notify/`, `hsm/replay.py` |
| Web app | Flask API + Leaflet map, time travel by hour, focus mode, visit-route planner; Docker image deployed on Render | `hsm/webapp/`, `Dockerfile`, `render.yaml` |

## Architecture

```mermaid
flowchart LR
    A[Raw exports<br/>devices, soil, weather,<br/>gateway sites CSV] --> B[Bronze<br/>raw rows verbatim]
    B --> C[Silver<br/>typed, flagged,<br/>deduplicated]
    C --> D[Gold<br/>uplinks, silences,<br/>device-hour table]
    D --> E[Models<br/>state, outage risk,<br/>gateway, battery, anomaly]
    E --> F[Integration<br/>diagnosis, priority]
    F --> G[Replay / live cycle<br/>e-mail alerts]
    F --> H[prepare → appdata/]
    H --> I[Flask API + Leaflet web app]
```

## Results (from the project's own evaluation)

All figures come from `docs/SYSTEM.md`, `docs/m1_evaluation.json` and `replay_results/replay_evaluation.json`.
Forecasts were trained and selected on earlier months and tested on October–November 2026.

| Question | Result | Caveat |
|---|---|---|
| Will a soil probe (Sensoterra) have a prolonged outage within 7 days? | AUC 0.87; 53 % of prolonged outages warned of, median 139 h ahead | 1.17 false-alert episodes per sensor-week |
| Will a weather / wind station stop sending within 24 h? | AUC 0.80 / 0.81 | low base rate (PR-AUC 0.21 / 0.30) |
| Will a soil probe stop sending within 24 h? | AUC 0.59 | barely predictable; reported as weak |
| Is a missed message the start of a real outage? (soil probes) | AUC 0.92 | |
| Can gateway outages be predicted? | No (AUC 0.44–0.50 for every tested signal) | the app shows historical rates instead |
| Hour-by-hour replay, Aug–Nov 2026 | e-mail sent for 361 of 361 outages where the sensor itself stopped; 94 % of outages ≥ 6 h that were still ongoing at an hourly check were notified | notification policy was tuned on this replay (in-sample) |

Families with too few outage events in the test months have **no accuracy claim**. There are no repair records, so an
"outage" means "stopped delivering data". See [Limitations](docs/SYSTEM.md#main-limitations).

## Data availability

The raw sensor data from the City of Hildesheim's LoRaWAN platform is **confidential**. It is not included in this
repository, not even as a sample, and no synthetic or fabricated sensor data is used anywhere. The repository contains
the pipeline's outputs (prepared app data, trained models, evaluation results), so the web app and the unit, alert and
web-app tests run without the raw data; the data pipeline, model training and the replay need authorized access to the original exports.
Details, including the raw files and columns the pipeline reads: [`docs/DATA.md`](docs/DATA.md).

## Run it

Requires Python 3.12 or 3.13. The prepared data for the web app (`appdata/`) is included, so the app runs without the raw exports.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m hsm.cli app --data appdata                   # open http://localhost:8050
```

All dependencies are pinned to exact versions. scikit-learn is pinned to 1.9.1, the version the committed models in
`models/` were trained with (recorded in `models/meta.json`); live scoring logs a warning if the installed versions differ.

With Docker:

```bash
docker build -t hsm . && docker run -p 8050:8050 hsm
```

Map tiles (BKG TopPlusOpen, OpenStreetMap, Esri) and building footprints (OpenStreetMap Overpass) need an internet connection.

## Tests

```bash
pip install -r requirements-dev.txt   # runtime packages plus pytest and ruff, pinned
pytest -q -rs tests
```

On a fresh clone this runs the unit tests, the notification and e-mail logic (dry run, nothing is sent) and the web-app API
tests on `appdata/`. Tests that need the raw sensor exports or the full data foundation are **skipped with a reason**,
because the raw exports are confidential (see [Data availability](#data-availability)). With the data available, the full suite (including the
causality checks that rebuild a subset with and without a cutoff date and compare the outputs) runs with:

```bash
FOUNDATION=<foundation dir> RAW=<raw export dir> HSM_REPLAY=<replay dir> pytest -q tests
```

GitHub Actions runs the test suite and a web-app smoke test on Python 3.12 and 3.13 for every push.

## Full pipeline (needs authorized access to the confidential raw exports)

```bash
cp config/hsm.example.yaml config/hsm.yaml                    # edit paths and recipients; no secrets in this file
python -m hsm.cli build-foundation --raw <exports> --out foundation
python -m hsm.cli analyse   --foundation foundation            # Module 1, risk, gateway, battery, anomaly + evaluation
python -m hsm.cli replay    --foundation foundation --out replay        # causal replay, dry-run e-mails, demonstrations
python -m hsm.cli train     --foundation foundation --models models && cp replay/warning_thresholds.json models/
python -m hsm.cli prepare   --foundation foundation --replay replay --out appdata
python -m hsm.cli app       --data appdata
```

Live operation, e-mail set-up and the remaining commands are described below and in [`docs/EMAIL_ALERTS.md`](docs/EMAIL_ALERTS.md).

## Repository layout

```
hsm/                 Python package: data layers, models, notification engine, web app
  m1/                communication state, Markov/HMM forecasts, model selection
  notify/            incident engine, SMTP mailer, e-mail templates
  webapp/            Flask app, static JS/CSS, data preparation for the app
appdata/             prepared data the web app serves (included)
models/              trained models used by the live cycle
replay_results/      replay evaluation and example alert e-mails
docs/                method, mathematics, results and limitations of every component
tests/               pytest suite
run_*.py             stand-alone scripts for each stage
```

## Documentation

| Document | Content |
|---|---|
| [`docs/SYSTEM.md`](docs/SYSTEM.md) | Every component: method, mathematics, results, limitations, post-inspection revisions |
| [`docs/MODULE1.md`](docs/MODULE1.md) | Communication state and outage forecasting (Module 1) |
| [`docs/NETWORK.md`](docs/NETWORK.md) | Radio-link analysis and gateway placement |
| [`docs/MANUFACTURER_SPECS.md`](docs/MANUFACTURER_SPECS.md) | Manufacturer-derived validity rules with sources |
| [`docs/EMAIL_ALERTS.md`](docs/EMAIL_ALERTS.md) | Turning on real e-mail alerts |
| [`docs/DATA.md`](docs/DATA.md) | Data availability, what can be reproduced, raw files and columns |

---

# Technical reference

## Web app: feature reference
**Live demo:** https://hildesheim-sensor-monitoring.onrender.com (free server: the first visit can take about a minute to wake up).

An interactive map of the whole network for operators and repair staff, in plain language:
- **Map.** Sensors at their real GPS positions, coloured red, yellow or green, with a flat icon for what each one measures and a battery badge (approximate % where the battery voltage is measured). Gateways are shown as larger tiles. Base map: **TopPlusOpen Light Grey** from the German federal mapping agency (BKG), with Light, Colour, Grey, OpenStreetMap and satellite as alternatives.
- **Time control.** A calendar, an hour slider and ▶ to play a whole day: the network exactly as the system saw it at any hour since April 2026.
- **Sensor panel.** One status card (what is wrong, why, what to do, site visit yes/no), 🧭 Directions in Google Maps, battery, an **AI check** (breakdown forecast plus measurement reliability) and a **History & last contact** dropdown (last contact, 120-day charts, past breakdowns).
- **Focus mode.** Selecting a sensor fades the others and draws lines to the gateways that actually received its messages, coloured by measured signal strength.
- **Check these first.** A simple priority list (most urgent first, Details opens the panel) and a **🚐 Visit route**: the shortest round to every sensor that needs a site visit, opened in Google Maps.
- **📶 Improve network.** Weak-signal areas from measured messages, a draggable **new gateway** pin showing which sensors would get a better signal or a backup gateway, **✨ Suggest best spot**, and 2D building footprints from OpenStreetMap with a count of buildings in the way. Method: [`docs/NETWORK.md`](docs/NETWORK.md).
- **Alerts & e-mails**, **Gateways**, **How good are the predictions?** and **Help** tabs.

```
pip install -r requirements.txt
python -m hsm.cli app --data appdata          # then open http://localhost:8050
```
Or double-click `start_app.bat` (Windows) or `start_app.sh` (macOS / Linux). To host it on a server: `docker build -t hsm . && docker run -p 8050:8050 hsm`.

The `appdata/` folder is produced by `python -m hsm.cli prepare --foundation foundation --replay replay --out appdata`. It is already included in the delivery, so the app runs straight away. The map background (BKG TopPlusOpen, OpenStreetMap, Esri) and the building footprints (OpenStreetMap Overpass) need an internet connection; everything else runs offline.

**E-mail alerts** (only "sensor stopped working" and "may stop within 24 hours", with location and Google Maps directions): see [`docs/EMAIL_ALERTS.md`](docs/EMAIL_ALERTS.md) for turning on real e-mails with Gmail or from the online app.

**Live operation.** Run `python -m hsm.cli app --data appdata --live-config config/hsm.yaml --models models --host 0.0.0.0`. Every poll interval the app re-reads the exports, runs all models, sends the e-mails (dry-run unless enabled) and refreshes the map. A "Check now" button starts a cycle at once.

## Quickstart (full pipeline)
```
pip install -r requirements.txt
cp config/hsm.example.yaml config/hsm.yaml                    # edit paths and recipients; no secrets in this file
python -m hsm.cli build-foundation --raw <exports> --out foundation
python -m hsm.cli analyse   --foundation foundation            # Module 1, risk, gateway, battery, anomaly + evaluation
python -m hsm.cli replay    --foundation foundation --out replay        # causal replay, dry-run e-mails, demonstrations
python -m hsm.cli train     --foundation foundation --models models && cp replay/warning_thresholds.json models/
python -m hsm.cli dashboard --foundation foundation --replay replay --out dashboard.html --serve   # http://localhost:8050
python -m hsm.cli notify-test --config config/hsm.yaml        # test e-mail (dry-run unless enabled)
python -m hsm.cli monitor   --config config/hsm.yaml --models models          # live loop (--once for one cycle)
python -m hsm.cli ack       --config config/hsm.yaml --incident <id>          # acknowledge (stops escalation)
pip install -r requirements-dev.txt && pytest -q tests
```
**Real e-mail** is sent only when `notifications.enabled: true` **and** `dry_run: false`, with credentials in the environment:
`HSM_SMTP_HOST`, `HSM_SMTP_PORT`, `HSM_SMTP_USER`, `HSM_SMTP_PASSWORD`, `HSM_SMTP_FROM`. Replay, evaluation and tests always run dry.

# Data foundation

Reproduces every table from the four original files (`devices_raw.csv`, `bodenfeuchte_raw.csv`, `weather_raw.csv`, `*Gateway_Standorte.csv`).

```
python run_foundation.py --raw <dir with the raw files> --out <output dir>            # full build (~11 min)
python run_foundation.py --raw ... --out ... --cutoff 2026-08-25                       # state of knowledge at a moment
FOUNDATION=<output dir> RAW=<raw dir> pytest -q tests                                  # verification suite
```
`manifest.json` records input SHA-256, code SHA-256, package versions, row counts, observation ends and the provenance of every constant.

## Layers
| layer | tables | rule |
|---|---|---|
| bronze | `bronze_{devices,soil,weather,gateways}` | every raw row verbatim as text + `raw_row_id` (`source:line`) + parsed `t` (UTC) |
| silver | `silver_{devices,soil,weather,gateways_official}` | typed, units harmonised, **flags instead of deletions**; duplicates marked `dup_rank` (0 first, >0 exact copy, -1 conflicting copy); failed backend inserts parsed (`ingestion_failed`, `error_class`, `error_detail`, `failed_batch_id`, recovered values `rec_*`); **record-level** flags (`flag_*`, decide `data_valid`) vs **field-level** clean columns (`*_clean`, `ec_us_cm`; raw kept) |
| gold | `gold_uplinks`, `gold_uplink_records`, `gold_gateway_sites`, `gold_radio_records`, `gold_silences`, `gold_reception_gaps`, `gold_hmm_fits`, `gold_network_hours`, `gold_site_hour`, `gold_device_hour` | causal derivations; every uplink links to its raw records |

## Availability definitions (all bounded in [0, 1])
Expected reports are **slots**; an arrival fills at most one slot; arrivals within half an interval of the previous filled slot are **excess reports** (counted separately).

| measure | arrivals counted | schedule | meaning |
|---|---|---|---|
| `service_availability` | uplinks whose data was **stored** in the family's measurement table | declared nominal | primary KPI: was the expected data delivered? |
| `valid_data_availability` | stored and not flagged corrupt / error code / outside the manufacturer range / stuck (record level; field-level problems such as censored GWC do not count) | declared nominal | usable data |
| `reception_availability` | any record (incl. radio metadata and failed inserts) | declared nominal | did the system hear the sensor? |
| `mode_availability` | stored data | reporting mode inferred causally (e.g. Sensoterra 24 h mode) | link reliability given what the sensor is trying to send |

Differences attribute causes: reception without storage = backend / data path; nominal vs mode = sensor in reduced reporting mode.

## Outage declaration (causal, an operational definition)
For each silence, `declared_at` is computed from information available when the silence began: the device's HMM2 fitted on the previous 28 days (weekly refit, excluding silences already declared), Beta estimate for reduced-mode slots, and the floor `max(24 h, 2 × mode interval)` (Agvolution 72 h, Bigbelly 48 h). `status`: declared / burst / undetermined. `scope_at_declaration` uses only declarations known at that moment; `scope_final` is the retrospective revision. `retro_annotation` is evaluation/descriptive only.

## Prediction eligibility (`gold_device_hour.eligible_for_prediction`)
Observable at the hour end: service started, inside the data table's observation window, at least 14 days of history, and not inside a **declared** outage. A silence that is developing but not yet declared stays eligible and is marked `developing_silence`. Whether a label can be scored (outcome observable before the export end) is an evaluation rule, applied in the evaluation module, never in eligibility.

## Constants
All constants live in `hsm/config.py` with provenance (`external`, `declared`, `physical`, `structural`, `operational`, `exploratory`, `retrospective`) and permitted use. Removed full-history constants: Sensoterra 24 h-mode loss 0.091 (now causal Beta estimate), family-median loss fallback (now Beta prior), gateway sites discovered from the full data (now causal site registry), HMM fitted on full history (now weekly causal fits).

## Manufacturer-informed rules (v2, 2026-11-20)
Every constant now carries `sources` (ids in `config.SOURCES`) and a `verification` level; external constants must have a source (enforced at import). Full rule table, effects and source URLs: [`docs/MANUFACTURER_SPECS.md`](docs/MANUFACTURER_SPECS.md). Changes against v1:

| change | columns |
|---|---|
| soil temperature validity uses the manufacturer range; > 40 C inside the range = exposure (valid) | `flag_soil_temp_out_of_spec` (replaces `flag_soil_temp_implausible`), `flag_soil_temp_exposure_suspected`, `soil_temp_range_source` |
| CLOVER GWC = 0 is censored (dry end of the conversion table) | `flag_gwc_censored_dry`, `gwc_clean` |
| CLOVER remaining days above the rated 11-year life are impossible (bound was 20000, exploratory) | `flag_remaining_days_implausible`, `battery_remaining_days_clean` |
| Dragino EC in uS/cm; unscaled whole-number glitches | `ec_us_cm`, `flag_ec_suspected_unscaled` |
| MeteoWind direction undefined at calm | `flag_wind_calm`, `wind_dir_clean` |
| Adeunis -99 temperature | `device_temp_c_clean` |
| LoRa link-margin and saturation flags; families without radio metrics | `gold_uplinks.flag_snr_below_sf12_reference_floor`, `flag_rssi_below_sf12_reference_sensitivity`, `flag_beyond_sf12_reference_limits`, `flag_rssi_near_saturation`, `radio_metrics_available` (same flags per record in `silver_devices`) |
| documented meaning of the Sensoterra 24 h mode | `gold_device_hour.svc_mode_meaning` |
| battery signal per family (no voltage-to-percent conversion) | `config.BATTERY_OBSERVABILITY` |

## Foundation v3 fixes (2026-11-20)
- **Span-anchored uplink merging:** no chained uplinks beyond 60 s.
- **Service ledger timing:** uses `t_data`, the time the first stored measurement record became available.
- **Stored data must carry a measurement** (`stored_without_measurement` flags metadata-only uplinks).
- **Strict channel validity:** a causal channel registry (Dragino ch1–4, Agvolution profile/cap_air) defines the expected channels; `data_valid` requires all of them, `data_valid_any` at least one.
- **Reporting mode from reception:** the service ledger's reporting mode is the mode inferred from reception (what the device sends), so storage failures cannot fake a mode.
- **Renamed flags:** `flag_beyond_sf12_reference_limits` (link margin cannot be established), `flag_soil_temp_exposure_suspected`, `flag_ec_suspected_unscaled`.

## Module 1
See [`docs/MODULE1.md`](docs/MODULE1.md).
