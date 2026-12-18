from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.cricket.importers import parse_csv_text, parse_json_text, validate_player_records
from backend.cricket.import_service import import_player_records
from backend.cricket.intelligence_models import ImportBatch


def test_csv_and_json_import_validation():
    csv_records = parse_csv_text("full_name,gender,country_code,external_id\nPlayer One,women,IND,one\n")
    json_records = parse_json_text('[{"name":"Player Two","gender":"men","country_code":"AUS"}]')

    accepted_csv, rejected_csv = validate_player_records(csv_records)
    accepted_json, rejected_json = validate_player_records(json_records)

    assert accepted_csv and not rejected_csv
    assert accepted_json and not rejected_json


def test_import_reports_duplicates_and_invalid_rows(db_session: Session):
    records = [
        {"full_name": "Duplicate Test", "gender": "men", "external_id": "dup-1"},
        {"full_name": "Duplicate Test", "gender": "men", "external_id": "dup-1"},
        {"full_name": "", "gender": "men"},
    ]

    batch = import_player_records(
        db_session,
        records,
        name="Test import",
        source_name="Test source",
        source_url=None,
        file_format="json",
        data_status="unverified",
    )

    assert batch.rows_total == 3
    assert batch.rows_accepted == 1
    assert batch.rows_rejected == 2
    assert batch.duplicate_rows == 1
    assert db_session.get(ImportBatch, batch.id) is not None


def test_import_api_history_and_payload(client: TestClient):
    response = client.post(
        "/api/v1/imports/players",
        json={
            "name": "API CSV import",
            "source_name": "Documented test source",
            "source_url": "https://example.com/attribution",
            "file_format": "csv",
            "data_status": "unverified",
            "text": "full_name,gender,country_code\nAPI Player,mixed,ZZZ\n",
        },
    )

    assert response.status_code == 200
    assert response.json()["rows_total"] == 1

    history = client.get("/api/v1/imports/history")
    assert history.status_code == 200
    assert history.json()[0]["name"] == "API CSV import"
