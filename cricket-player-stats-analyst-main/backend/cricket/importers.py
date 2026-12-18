import csv
import io
import json
from typing import Iterable


def parse_csv_text(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError("CSV does not contain a header row")
    return [dict(row) for row in reader]


def parse_json_text(text: str) -> list[dict]:
    payload = json.loads(text)
    if isinstance(payload, dict):
        if isinstance(payload.get("records"), list):
            payload = payload["records"]
        elif isinstance(payload.get("data"), list):
            payload = payload["data"]
        else:
            payload = [payload]
    if not isinstance(payload, list):
        raise ValueError("JSON import must contain an object or a list of objects")
    if not all(isinstance(record, dict) for record in payload):
        raise ValueError("Every JSON import record must be an object")
    return payload


def validate_player_records(records: Iterable[dict]) -> tuple[list[dict], list[dict]]:
    accepted: list[dict] = []
    rejected: list[dict] = []
    for row_number, record in enumerate(records, start=1):
        name = str(record.get("full_name") or record.get("name") or "").strip()
        if not name:
            rejected.append(
                {
                    "row_number": row_number,
                    "code": "missing_full_name",
                    "message": "full_name or name is required",
                    "raw_record": record,
                }
            )
            continue
        if len(name) > 200:
            rejected.append(
                {
                    "row_number": row_number,
                    "code": "full_name_too_long",
                    "message": "full_name must be at most 200 characters",
                    "raw_record": record,
                }
            )
            continue

        gender = str(record.get("gender") or "unknown").strip().lower()
        if gender not in {"men", "women", "mixed", "unknown"}:
            rejected.append(
                {
                    "row_number": row_number,
                    "code": "invalid_gender",
                    "message": "gender must be men, women, mixed or unknown",
                    "raw_record": record,
                }
            )
            continue

        country_code = record.get("country_code")
        if country_code is not None:
            country_code = str(country_code).strip().upper()
            if len(country_code) != 3:
                rejected.append(
                    {
                        "row_number": row_number,
                        "code": "invalid_country_code",
                        "message": "country_code must be a 3-letter ISO code",
                        "raw_record": record,
                    }
                )
                continue

        short_name = str(record.get("short_name") or "").strip() or None
        external_id = str(record.get("external_id") or "").strip() or None
        if short_name and len(short_name) > 100:
            rejected.append(
                {
                    "row_number": row_number,
                    "code": "short_name_too_long",
                    "message": "short_name must be at most 100 characters",
                    "raw_record": record,
                }
            )
            continue
        if external_id and len(external_id) > 255:
            rejected.append(
                {
                    "row_number": row_number,
                    "code": "external_id_too_long",
                    "message": "external_id must be at most 255 characters",
                    "raw_record": record,
                }
            )
            continue

        accepted.append(
            {
                "full_name": name,
                "short_name": short_name,
                "gender": gender,
                "country_code": country_code,
                "external_id": external_id,
            }
        )
    return accepted, rejected
