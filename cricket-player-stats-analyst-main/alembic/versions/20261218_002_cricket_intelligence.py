"""cricket intelligence database

Revision ID: 20261218_002
Revises: 20261218_001
Create Date: 2026-12-18
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261218_002"
down_revision: Union[str, None] = "20261218_001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    player_status = sa.Enum("active", "retired", "unknown", name="player_status")
    playing_role = sa.Enum(
        "batter",
        "bowler",
        "all_rounder",
        "wicket_keeper",
        "wicket_keeper_batter",
        "unknown",
        name="playing_role",
    )
    team_type = sa.Enum("international", "domestic", "franchise", "club", "other", name="team_type")
    verification = sa.Enum(
        "verified",
        "incomplete",
        "unverified",
        "synthetic_demo",
        name="data_verification_status",
    )
    statistics_scope = sa.Enum("career", "format", "competition", "season", "team", name="statistics_scope")
    import_status = sa.Enum(
        "pending",
        "validating",
        "completed",
        "completed_with_errors",
        "failed",
        name="import_status",
    )

    op.add_column("players", sa.Column("external_id", sa.String(length=255), nullable=True))
    op.create_index("ix_players_external_id", "players", ["external_id"], unique=True)

    team_type.create(op.get_bind(), checkfirst=True)
    op.add_column("teams", sa.Column("team_type", team_type, nullable=False, server_default="other"))
    op.add_column("teams", sa.Column("external_id", sa.String(length=255), nullable=True))
    op.create_index("ix_teams_external_id", "teams", ["external_id"], unique=True)

    op.rename_table("team_players", "team_memberships")

    op.add_column("matches", sa.Column("venue_id", sa.Integer(), nullable=True))
    op.add_column("matches", sa.Column("external_id", sa.String(length=255), nullable=True))
    op.create_index("ix_matches_external_id", "matches", ["external_id"], unique=True)

    op.create_table(
        "countries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("iso_code", sa.String(length=3), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("iso_code"),
    )
    op.create_index("ix_countries_iso_code", "countries", ["iso_code"], unique=True)

    op.create_table(
        "venues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("city", sa.String(length=150), nullable=True),
        sa.Column("country_id", sa.Integer(), nullable=True),
        sa.Column("external_id", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["country_id"], ["countries.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_venues_name", "venues", ["name"])
    op.create_index("ix_venues_external_id", "venues", ["external_id"], unique=True)
    op.create_foreign_key("fk_matches_venue_id", "matches", "venues", ["venue_id"], ["id"], ondelete="SET NULL")

    op.create_table(
        "player_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("birth_place", sa.String(length=200), nullable=True),
        sa.Column("country_id", sa.Integer(), nullable=True),
        sa.Column("playing_role", playing_role, nullable=False),
        sa.Column("status", player_status, nullable=False),
        sa.Column("batting_style", sa.String(length=100), nullable=True),
        sa.Column("bowling_style", sa.String(length=100), nullable=True),
        sa.Column("biography", sa.Text(), nullable=True),
        sa.Column("external_ids", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["country_id"], ["countries.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("player_id"),
    )

    op.create_table(
        "batting_innings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("runs", sa.Integer(), nullable=False),
        sa.Column("balls", sa.Integer(), nullable=True),
        sa.Column("fours", sa.Integer(), nullable=True),
        sa.Column("sixes", sa.Integer(), nullable=True),
        sa.Column("not_out", sa.Boolean(), nullable=False),
        sa.Column("dismissal", sa.String(length=100), nullable=True),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "player_id", "innings_number", name="uq_batting_innings"),
    )
    op.create_index("ix_batting_innings_match_id", "batting_innings", ["match_id"])
    op.create_index("ix_batting_innings_player_id", "batting_innings", ["player_id"])

    op.create_table(
        "bowling_innings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("overs", sa.Float(), nullable=True),
        sa.Column("maidens", sa.Integer(), nullable=True),
        sa.Column("runs_conceded", sa.Integer(), nullable=True),
        sa.Column("wickets", sa.Integer(), nullable=False),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "player_id", "innings_number", name="uq_bowling_innings"),
    )
    op.create_index("ix_bowling_innings_match_id", "bowling_innings", ["match_id"])
    op.create_index("ix_bowling_innings_player_id", "bowling_innings", ["player_id"])

    op.create_table(
        "fielding_performances",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("catches", sa.Integer(), nullable=False),
        sa.Column("stumpings", sa.Integer(), nullable=False),
        sa.Column("run_outs", sa.Integer(), nullable=False),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "player_id", name="uq_fielding_performance"),
    )
    op.create_index("ix_fielding_performances_match_id", "fielding_performances", ["match_id"])
    op.create_index("ix_fielding_performances_player_id", "fielding_performances", ["player_id"])

    op.create_table(
        "player_career_statistics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("scope", statistics_scope, nullable=False),
        sa.Column("format_id", sa.Integer(), nullable=True),
        sa.Column("competition_id", sa.Integer(), nullable=True),
        sa.Column("season_id", sa.Integer(), nullable=True),
        sa.Column("batting_matches", sa.Integer(), nullable=True),
        sa.Column("batting_innings", sa.Integer(), nullable=True),
        sa.Column("runs", sa.Integer(), nullable=True),
        sa.Column("highest_score", sa.Integer(), nullable=True),
        sa.Column("batting_average", sa.Float(), nullable=True),
        sa.Column("batting_strike_rate", sa.Float(), nullable=True),
        sa.Column("centuries", sa.Integer(), nullable=True),
        sa.Column("half_centuries", sa.Integer(), nullable=True),
        sa.Column("fours", sa.Integer(), nullable=True),
        sa.Column("sixes", sa.Integer(), nullable=True),
        sa.Column("not_outs", sa.Integer(), nullable=True),
        sa.Column("bowling_matches", sa.Integer(), nullable=True),
        sa.Column("bowling_innings", sa.Integer(), nullable=True),
        sa.Column("overs", sa.Float(), nullable=True),
        sa.Column("maidens", sa.Integer(), nullable=True),
        sa.Column("runs_conceded", sa.Integer(), nullable=True),
        sa.Column("wickets", sa.Integer(), nullable=True),
        sa.Column("bowling_average", sa.Float(), nullable=True),
        sa.Column("economy", sa.Float(), nullable=True),
        sa.Column("bowling_strike_rate", sa.Float(), nullable=True),
        sa.Column("best_bowling_overs", sa.Integer(), nullable=True),
        sa.Column("best_bowling_wickets", sa.Integer(), nullable=True),
        sa.Column("five_wicket_hauls", sa.Integer(), nullable=True),
        sa.Column("catches", sa.Integer(), nullable=True),
        sa.Column("stumpings", sa.Integer(), nullable=True),
        sa.Column("run_outs", sa.Integer(), nullable=True),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["competition_id"], ["competitions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["format_id"], ["formats.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["season_id"], ["seasons.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "player_id",
            "scope",
            "format_id",
            "competition_id",
            "season_id",
            name="uq_player_statistics_scope",
        ),
    )
    op.create_index("ix_player_career_statistics_player_id", "player_career_statistics", ["player_id"])
    op.create_index("ix_player_career_statistics_format_id", "player_career_statistics", ["format_id"])

    op.create_table(
        "player_milestones",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("format_id", sa.Integer(), nullable=True),
        sa.Column("milestone_type", sa.String(length=100), nullable=False),
        sa.Column("record_value", sa.String(length=100), nullable=False),
        sa.Column("achieved_on", sa.Date(), nullable=True),
        sa.Column("match_id", sa.Integer(), nullable=True),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["format_id"], ["formats.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("player_id", "milestone_type", "record_value", "achieved_on", name="uq_player_milestone"),
    )
    op.create_index("ix_player_milestones_player_id", "player_milestones", ["player_id"])
    op.create_index("ix_player_milestones_milestone_type", "player_milestones", ["milestone_type"])

    op.create_table(
        "import_batches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=False),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("file_format", sa.String(length=20), nullable=False),
        sa.Column("status", import_status, nullable=False),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("rows_total", sa.Integer(), nullable=False),
        sa.Column("rows_accepted", sa.Integer(), nullable=False),
        sa.Column("rows_rejected", sa.Integer(), nullable=False),
        sa.Column("duplicate_rows", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "import_errors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=True),
        sa.Column("entity_type", sa.String(length=100), nullable=True),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("message", sa.String(length=1000), nullable=False),
        sa.Column("raw_record", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["batch_id"], ["import_batches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_import_errors_batch_id", "import_errors", ["batch_id"])


def downgrade() -> None:
    op.drop_table("import_errors")
    op.drop_table("import_batches")
    op.drop_index("ix_player_milestones_milestone_type", table_name="player_milestones")
    op.drop_index("ix_player_milestones_player_id", table_name="player_milestones")
    op.drop_table("player_milestones")
    op.drop_index("ix_player_career_statistics_format_id", table_name="player_career_statistics")
    op.drop_index("ix_player_career_statistics_player_id", table_name="player_career_statistics")
    op.drop_table("player_career_statistics")
    op.drop_index("ix_fielding_performances_player_id", table_name="fielding_performances")
    op.drop_index("ix_fielding_performances_match_id", table_name="fielding_performances")
    op.drop_table("fielding_performances")
    op.drop_index("ix_bowling_innings_player_id", table_name="bowling_innings")
    op.drop_index("ix_bowling_innings_match_id", table_name="bowling_innings")
    op.drop_table("bowling_innings")
    op.drop_index("ix_batting_innings_player_id", table_name="batting_innings")
    op.drop_index("ix_batting_innings_match_id", table_name="batting_innings")
    op.drop_table("batting_innings")
    op.drop_table("player_profiles")
    op.drop_constraint("fk_matches_venue_id", "matches", type_="foreignkey")
    op.drop_index("ix_venues_external_id", table_name="venues")
    op.drop_index("ix_venues_name", table_name="venues")
    op.drop_table("venues")
    op.drop_index("ix_countries_iso_code", table_name="countries")
    op.drop_table("countries")
    op.drop_index("ix_matches_external_id", table_name="matches")
    op.drop_column("matches", "external_id")
    op.drop_column("matches", "venue_id")
    op.drop_constraint("uq_team_player", "team_memberships", type_="unique")
    op.rename_table("team_memberships", "team_players")
    op.drop_index("ix_teams_external_id", table_name="teams")
    op.drop_column("teams", "external_id")
    op.drop_column("teams", "team_type")
    op.drop_index("ix_players_external_id", table_name="players")
    op.drop_column("players", "external_id")
