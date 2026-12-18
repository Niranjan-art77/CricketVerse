from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.cricket import models
from backend.cricket.importers import validate_player_records
from backend.cricket.intelligence_models import (
    DataVerificationStatus,
    ImportBatch,
    ImportError,
    ImportStatus,
    PlayerSourceIdentity,
)


def import_player_records(
    db: Session,
    records: list[dict],
    *,
    name: str,
    source_name: str,
    source_url: str | None,
    file_format: str,
    data_status: DataVerificationStatus,
) -> ImportBatch:
    if not name.strip() or not source_name.strip():
        raise ValueError("Import name and source_name must not be blank")
    if isinstance(data_status, str):
        data_status = DataVerificationStatus(data_status)
    batch = ImportBatch(
        name=name,
        source_name=source_name,
        source_url=source_url,
        file_format=file_format,
        status=ImportStatus.VALIDATING,
        data_status=data_status,
        rows_total=len(records),
    )
    db.add(batch)
    db.flush()

    accepted, rejected = validate_player_records(records)
    accepted_count = 0
    duplicate_count = 0
    seen_external_ids: set[str] = set()
    seen_names: set[str] = set()
    identity_source_name = source_name.strip().casefold()

    for error in rejected:
        db.add(
            ImportError(
                batch_id=batch.id,
                row_number=error["row_number"],
                entity_type="player",
                code=error["code"],
                message=error["message"],
                raw_record=error["raw_record"],
            )
        )

    for record in accepted:
        external_id = record["external_id"]
        normalized_name = record["full_name"].strip().casefold()
        if (external_id and external_id in seen_external_ids) or (
            not external_id and normalized_name in seen_names
        ):
            duplicate_count += 1
            db.add(
                ImportError(
                    batch_id=batch.id,
                    entity_type="player",
                    code="duplicate_player",
                    message="A duplicate player row was found in this import batch",
                    raw_record=record,
                )
            )
            continue
        if external_id:
            identity = db.query(PlayerSourceIdentity).filter_by(
                source_name=identity_source_name,
                source_id=str(external_id),
            ).first()
            if identity is not None:
                duplicate_count += 1
                db.add(
                    ImportError(
                        batch_id=batch.id,
                        entity_type="player",
                        code="duplicate_player",
                        message="This source identifier is already mapped to a player",
                        raw_record=record,
                    )
                )
                seen_external_ids.add(external_id)
                continue

        candidates = db.query(models.Player).filter(
            func.lower(models.Player.full_name) == normalized_name,
            models.Player.gender == models.Gender(record["gender"]),
        ).all()
        if not external_id and candidates:
            duplicate_count += 1
            db.add(
                ImportError(
                    batch_id=batch.id,
                    entity_type="player",
                    code="duplicate_player",
                    message="A player with this name and gender already exists",
                    raw_record=record,
                )
            )
            seen_names.add(normalized_name)
            continue

        if len(candidates) > 1:
            duplicate_count += 1
            db.add(
                ImportError(
                    batch_id=batch.id,
                    entity_type="player",
                    code="ambiguous_player_identity",
                    message="Multiple same-name players match; identity mapping requires review",
                    raw_record=record,
                )
            )
            if external_id:
                seen_external_ids.add(external_id)
            continue

        if candidates:
            candidate = candidates[0]
            has_identity = (
                db.query(PlayerSourceIdentity.id)
                .filter(PlayerSourceIdentity.player_id == candidate.id)
                .first()
                is not None
            )
            if has_identity or candidate.external_id not in {None, external_id}:
                duplicate_count += 1
                db.add(
                    ImportError(
                        batch_id=batch.id,
                        entity_type="player",
                        code="ambiguous_player_identity",
                        message="A same-name player already has a different source identity",
                        raw_record=record,
                    )
                )
                if external_id:
                    seen_external_ids.add(external_id)
                continue
            player = candidate
        else:
            legacy_identifier = (
                db.query(models.Player.id)
                .filter(models.Player.external_id == external_id)
                .first()
                if external_id
                else None
            )
            player = models.Player(
                full_name=record["full_name"],
                short_name=record["short_name"],
                gender=models.Gender(record["gender"]),
                country_code=record["country_code"],
                external_id=None if legacy_identifier else external_id,
            )
            db.add(player)
            db.flush()

        if external_id:
            db.add(
                PlayerSourceIdentity(
                    player_id=player.id,
                    source_name=identity_source_name,
                    source_id=str(external_id),
                    source_url=source_url,
                    display_name=record["full_name"],
                    last_seen_at=datetime.now(timezone.utc),
                )
            )
            seen_external_ids.add(external_id)
        else:
            seen_names.add(normalized_name)
        accepted_count += 1

    batch.rows_accepted = accepted_count
    batch.rows_rejected = len(rejected) + duplicate_count
    batch.duplicate_rows = duplicate_count
    batch.status = (
        ImportStatus.COMPLETED_WITH_ERRORS
        if batch.rows_rejected
        else ImportStatus.COMPLETED
    )
    batch.completed_at = datetime.now(timezone.utc)
    batch.summary = {
        "entity_type": "player",
        "accepted": accepted_count,
        "rejected": len(rejected),
        "duplicates": duplicate_count,
    }
    db.commit()
    db.refresh(batch)
    return batch


def _get_or_create_player(
    db: Session,
    name: str,
    gender: models.Gender,
    source_id: str | None,
    *,
    source_name: str,
    incomplete: bool = False,
) -> models.Player:
    normalized_name = name.strip()
    identity_source_name = source_name.strip().casefold()
    if source_id:
        identity = db.query(PlayerSourceIdentity).filter_by(
            source_name=identity_source_name,
            source_id=str(source_id),
        ).first()
        if identity:
            identity.last_seen_at = datetime.now(timezone.utc)
            return identity.player

    candidates = db.query(models.Player).filter(
        func.lower(models.Player.full_name) == normalized_name.lower(),
        models.Player.gender == gender,
    ).all()
    if len(candidates) == 1:
        player = candidates[0]
        if source_id:
            existing_identity = db.query(PlayerSourceIdentity.id).filter(
                PlayerSourceIdentity.player_id == player.id
            ).first()
            if existing_identity:
                player = models.Player(full_name=normalized_name, gender=gender)
                db.add(player)
                db.flush()
    else:
        player = models.Player(full_name=normalized_name, gender=gender)
        db.add(player)
        db.flush()

    if source_id:
        db.add(
            PlayerSourceIdentity(
                player_id=player.id,
                source_name=identity_source_name,
                source_id=str(source_id),
                display_name=normalized_name,
                last_seen_at=datetime.now(timezone.utc),
            )
        )
    return player
