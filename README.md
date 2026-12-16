# Live Public Snapshots — Millhouse Data

[![Millhouse Data Status](https://img.shields.io/endpoint?url=https://millhousedata.com/badges/network.json)](https://millhousedata.com/api-status/)
[![Open Network Health in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Millhouse-Data/live-public-snapshots/blob/main/notebooks/01_network_health_and_alerts.ipynb)
[![Open Transit & Hazards in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Millhouse-Data/live-public-snapshots/blob/main/notebooks/02_transit_hazards_and_safety_overview.ipynb)

Daily **Flat Data** CSV snapshots of the [Millhouse Data](https://millhousedata.com/) observatory network, updated automatically once per day via GitHub Actions from [`/network-data.json`](https://millhousedata.com/network-data.json).

- **Live API Status & Badges:** https://millhousedata.com/api-status/
- **Official Sources & Licenses:** https://millhousedata.com/sources/
- **Technical Field Guide & Gotchas:** [`Millhouse-Data/open-public-data-sources`](https://github.com/Millhouse-Data/open-public-data-sources)

## Scope & Anti-Cannibalization Policy

This repository publishes **aggregated daily summary indicators only** (observatory status, last verified date, active alert counters, and single-line headline readings).
Full regional tables, historical charts, search filters, and local breakdowns live on [`millhousedata.com`](https://millhousedata.com/) and each observatory URL listed in the CSVs.

Observatories whose underlying open-data extracts are governed by **ODbL 1.0** (`colonnineoggi.it`, `/trafic/`, `/carburants/`, `/transports-urbains/`) host their full downloadable ODbL CSV extracts directly on their respective observatory pages and are indexed in [`data/odbl-extracts.csv`](data/odbl-extracts.csv).

## Snapshot Files (`data/`)

| File | Update mode | Description |
|---|---|---|
| [`data/latest-network-snapshot.csv`](data/latest-network-snapshot.csv) | Overwritten daily | Latest status, `last_good_date`, `alert_count`, `latest_reading`, `pages`, and `url` for every observatory. |
| [`data/daily-network-summary.csv`](data/daily-network-summary.csv) | Append-only (1 row/UTC day) | Daily network totals: observatories, operational vs delayed counts, countries, pages, and total active alerts. |
| [`data/daily-alerts-history.csv`](data/daily-alerts-history.csv) | Append-only (daily) | Historical log of observatories reporting `alert_count` or `latest_reading` for time-series analysis. |
| [`data/odbl-extracts.csv`](data/odbl-extracts.csv) | Static reference | Directory of ODbL-licensed observatories and where to download their full ODbL CSV extracts. |

## Ready-to-Run Google Colab Notebooks (`notebooks/`)

1. **[`01_network_health_and_alerts.ipynb`](notebooks/01_network_health_and_alerts.ipynb)** — [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Millhouse-Data/live-public-snapshots/blob/main/notebooks/01_network_health_and_alerts.ipynb)
   Visualizes operational vs delayed feeds, coverage by country, and the highest active alert counts.
2. **[`02_transit_hazards_and_safety_overview.ipynb`](notebooks/02_transit_hazards_and_safety_overview.ipynb)** — [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Millhouse-Data/live-public-snapshots/blob/main/notebooks/02_transit_hazards_and_safety_overview.ipynb)
   Focuses on the `flights-trains-strikes`, `weather-earthquakes`, and `recalls-safety` hubs and their daily alert history.

## How Automation Works

- `.github/workflows/daily-snapshot.yml` runs once daily (`cron: '37 6 * * *'`) in read-only HTTP mode against `https://millhousedata.com/network-data.json`.
- No write keys or repository secrets are stored on the origin server.
- `scripts/update_snapshots.py` uses Python 3.12+ standard library only and updates the CSVs idempotently by `snapshot_date_utc`.

## Citation & License

- **Data (`data/*.csv`):** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — please credit **Millhouse Data** with a link to `https://millhousedata.com/` (and the observatory `url` when citing a specific feed).
- **Scripts & Notebooks:** MIT License (see [`LICENSE`](LICENSE)).
