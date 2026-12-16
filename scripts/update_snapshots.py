#!/usr/bin/env python3
"""Daily Flat Data snapshot updater for Millhouse-Data/live-public-snapshots.

Fetches the public summary catalog from https://millhousedata.com/network-data.json
(or reads a local JSON file via --input) and writes idempotent UTF-8 CSV files in data/.
Uses Python 3.12+ standard library only.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

NETWORK_DATA_URL = "https://millhousedata.com/network-data.json"
USER_AGENT = (
    "Millhouse-Live-Snapshots/1.0 "
    "(+https://github.com/Millhouse-Data/live-public-snapshots)"
)

LATEST_COLUMNS = [
    "snapshot_date_utc",
    "slug",
    "name",
    "country",
    "hub",
    "update_frequency",
    "source_status",
    "last_good_date",
    "alert_count",
    "latest_reading",
    "pages",
    "url",
]

SUMMARY_COLUMNS = [
    "snapshot_date_utc",
    "updated_utc",
    "trackers_total",
    "trackers_operational",
    "trackers_delayed",
    "countries_total",
    "pages_total",
    "trackers_with_alerts",
    "total_active_alerts",
]

ALERTS_HISTORY_COLUMNS = [
    "snapshot_date_utc",
    "slug",
    "country",
    "hub",
    "source_status",
    "last_good_date",
    "alert_count",
    "latest_reading",
    "url",
]

ODBL_COLUMNS = [
    "slug",
    "country",
    "license",
    "license_url",
    "observatory_url",
    "extract_notes",
]

ODBL_EXTRACTS = [
    {
        "slug": "colonnine",
        "country": "IT",
        "license": "ODbL 1.0",
        "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "observatory_url": "https://colonnineoggi.it/",
        "extract_notes": "Weekly ODbL CSV extract of OpenStreetMap + Open Charge Map EV charging stations hosted on colonnineoggi.it.",
    },
    {
        "slug": "trafic",
        "country": "FR",
        "license": "ODbL 1.0",
        "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "observatory_url": "https://millhousedata.com/trafic/",
        "extract_notes": "Daily ODbL CSV extract of SNCF SIRI-SX rail disruptions merged with GTFS trip headsigns hosted on /trafic/.",
    },
    {
        "slug": "carburants",
        "country": "FR",
        "license": "ODbL 1.0",
        "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "observatory_url": "https://millhousedata.com/carburants/",
        "extract_notes": "Station brand enrichment from OpenStreetMap (ODbL) combined with French government fuel price feeds on /carburants/.",
    },
    {
        "slug": "transports-urbains",
        "country": "FR",
        "license": "ODbL 1.0",
        "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
        "observatory_url": "https://millhousedata.com/transports-urbains/",
        "extract_notes": "French urban transit alerts derived from transport.data.gouv.fr GTFS-RT feeds under ODbL on /transports-urbains/.",
    },
]


def fetch_network_json(url: str = NETWORK_DATA_URL, timeout: int = 30) -> dict:
    """Fetch network-data.json with an explicit User-Agent accepted by Cloudflare."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return html.unescape(str(value)).strip()


def _snapshot_date(payload: dict) -> str:
    updated_utc = str(payload.get("updated_utc") or "").strip()
    if len(updated_utc) >= 10 and updated_utc[4:5] == "-" and updated_utc[7:8] == "-":
        return updated_utc[:10]
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_odbl_extracts(data_dir: Path) -> Path:
    """Write static directory of ODbL-licensed observatories."""
    out = data_dir / "odbl-extracts.csv"
    _write_csv(out, ODBL_COLUMNS, ODBL_EXTRACTS)
    return out


def update_snapshots(payload: dict, data_dir: Path) -> dict:
    """Update all 4 CSV snapshot files idempotently from a network-data.json payload."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    snap_date = _snapshot_date(payload)
    updated_utc = str(payload.get("updated_utc") or "")
    counts = payload.get("counts") or {}
    trackers = list(payload.get("trackers") or [])

    # 1. latest-network-snapshot.csv (overwritten daily, sorted by country, slug)
    latest_rows: list[dict] = []
    alerts_today: list[dict] = []
    operational_count = 0
    delayed_count = 0
    with_alerts_count = 0
    total_alerts = 0

    for t in sorted(trackers, key=lambda item: (str(item.get("country") or ""), str(item.get("slug") or ""))):
        slug = str(t.get("slug") or "").strip()
        country = str(t.get("country") or "").strip()
        hub = str(t.get("hub") or "").strip()
        status = str(t.get("source_status") or "").strip()
        last_good = str(t.get("last_good_date") or "").strip()
        alert_val = t.get("alert_count")
        alert_str = "" if alert_val is None else str(int(alert_val))
        reading = _clean_text(t.get("latest_reading"))
        pages_val = t.get("pages")
        pages_str = "" if pages_val is None else str(int(pages_val))
        url = str(t.get("url") or "").strip()

        if status == "operational":
            operational_count += 1
        elif status == "delayed":
            delayed_count += 1

        if alert_val is not None:
            with_alerts_count += 1
            total_alerts += int(alert_val)

        latest_rows.append(
            {
                "snapshot_date_utc": snap_date,
                "slug": slug,
                "name": _clean_text(t.get("name")),
                "country": country,
                "hub": hub,
                "update_frequency": str(t.get("update_frequency") or "").strip(),
                "source_status": status,
                "last_good_date": last_good,
                "alert_count": alert_str,
                "latest_reading": reading,
                "pages": pages_str,
                "url": url,
            }
        )

        if alert_val is not None or reading:
            alerts_today.append(
                {
                    "snapshot_date_utc": snap_date,
                    "slug": slug,
                    "country": country,
                    "hub": hub,
                    "source_status": status,
                    "last_good_date": last_good,
                    "alert_count": alert_str,
                    "latest_reading": reading,
                    "url": url,
                }
            )

    _write_csv(data_dir / "latest-network-snapshot.csv", LATEST_COLUMNS, latest_rows)

    # 2. daily-network-summary.csv (append-only, idempotent by snapshot_date_utc)
    summary_path = data_dir / "daily-network-summary.csv"
    existing_summary = [
        r for r in _read_csv(summary_path) if r.get("snapshot_date_utc") != snap_date
    ]
    existing_summary.append(
        {
            "snapshot_date_utc": snap_date,
            "updated_utc": updated_utc,
            "trackers_total": str(counts.get("trackers", len(trackers))),
            "trackers_operational": str(operational_count),
            "trackers_delayed": str(delayed_count),
            "countries_total": str(counts.get("countries", len({r["country"] for r in latest_rows if r["country"]}))),
            "pages_total": str(counts.get("pages", sum(int(r["pages"] or 0) for r in latest_rows))),
            "trackers_with_alerts": str(with_alerts_count),
            "total_active_alerts": str(total_alerts),
        }
    )
    existing_summary.sort(key=lambda r: r.get("snapshot_date_utc", ""))
    _write_csv(summary_path, SUMMARY_COLUMNS, existing_summary)

    # 3. daily-alerts-history.csv (append-only, idempotent by (snapshot_date_utc, slug))
    alerts_path = data_dir / "daily-alerts-history.csv"
    existing_alerts = [
        r for r in _read_csv(alerts_path) if r.get("snapshot_date_utc") != snap_date
    ]
    existing_alerts.extend(alerts_today)
    existing_alerts.sort(key=lambda r: (r.get("snapshot_date_utc", ""), r.get("slug", "")))
    _write_csv(alerts_path, ALERTS_HISTORY_COLUMNS, existing_alerts)

    # 4. odbl-extracts.csv
    write_odbl_extracts(data_dir)

    return {
        "snapshot_date_utc": snap_date,
        "latest_rows": len(latest_rows),
        "summary_rows": len(existing_summary),
        "alerts_history_rows": len(existing_alerts),
        "odbl_rows": len(ODBL_EXTRACTS),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Update Millhouse Data Flat Data CSV snapshots")
    parser.add_argument("--input", type=Path, help="Optional local network-data.json file")
    parser.add_argument("--data-dir", type=Path, default=Path("data"), help="Output CSV directory")
    args = parser.parse_args()

    if args.input is not None:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    else:
        payload = fetch_network_json()

    result = update_snapshots(payload, args.data_dir)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
