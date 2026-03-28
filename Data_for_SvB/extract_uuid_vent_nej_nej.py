#!/usr/bin/env python3
"""Extract UUIDs from Generated_Buildings.geojson for specific completeness + ventilation rules.

Rule:
- FormularId is present
- Construction year is present (43S_BYGGAR or 43T_BYGGAR)
- height is numeric and > 0
- EgenAntalPlan (floors) is present
- VentTypFTX == "Nej" and VentTypFmed == "Nej"

Outputs:
- uuid_with_formular_year_height_floors_and_vent_nej_nej.txt
- uuid_with_formular_year_height_floors_and_vent_nej_nej.csv
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def is_present(value: Any) -> bool:
    if value is None:
        return False
    text = str(value).strip()
    return text != "" and text.lower() not in {"nan", "null", "none", "-"}


def to_float_or_none(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_yes_no(value: Any) -> str:
    return str(value or "").strip().lower()


def matches(properties: dict[str, Any]) -> bool:
    formular_ok = is_present(properties.get("FormularId"))
    year_ok = is_present(properties.get("43S_BYGGAR")) or is_present(properties.get("43T_BYGGAR"))
    floors_ok = is_present(properties.get("EgenAntalPlan"))

    height_value = to_float_or_none(properties.get("height"))
    height_ok = height_value is not None and height_value > 0

    ftx_ok = normalize_yes_no(properties.get("VentTypFTX")) == "nej"
    fmed_ok = normalize_yes_no(properties.get("VentTypFmed")) == "nej"

    return formular_ok and year_ok and floors_ok and height_ok and ftx_ok and fmed_ok


def main() -> None:
    here = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(description="Extract UUIDs for complete records with VentTypFTX/VentTypFmed = Nej.")
    parser.add_argument(
        "--input",
        type=Path,
        default=here / "Generated_Buildings.geojson",
        help="Path to Generated_Buildings.geojson",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=here,
        help="Directory for output txt/csv files",
    )
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    features = payload.get("features", [])
    rows: list[dict[str, Any]] = []

    for feature in features:
        properties = feature.get("properties") or {}
        uuid = str(properties.get("50A_UUID") or "").strip()
        if not uuid:
            continue
        if not matches(properties):
            continue

        rows.append(
            {
                "uuid": uuid,
                "FormularId": properties.get("FormularId"),
                "43S_BYGGAR": properties.get("43S_BYGGAR"),
                "43T_BYGGAR": properties.get("43T_BYGGAR"),
                "height": properties.get("height"),
                "EgenAntalPlan": properties.get("EgenAntalPlan"),
                "VentTypFTX": properties.get("VentTypFTX"),
                "VentTypFmed": properties.get("VentTypFmed"),
            }
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_txt = args.out_dir / "uuid_with_formular_year_height_floors_and_vent_nej_nej.txt"
    out_csv = args.out_dir / "uuid_with_formular_year_height_floors_and_vent_nej_nej.csv"

    with out_txt.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(f"{row['uuid']}\n")

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "uuid",
            "FormularId",
            "43S_BYGGAR",
            "43T_BYGGAR",
            "height",
            "EgenAntalPlan",
            "VentTypFTX",
            "VentTypFmed",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Matched UUIDs: {len(rows)}")
    print(f"TXT: {out_txt}")
    print(f"CSV: {out_csv}")


if __name__ == "__main__":
    main()

