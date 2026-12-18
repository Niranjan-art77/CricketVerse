"""match data engine and source identities

Revision ID: 20261218_003
Revises: 20261218_002
Create Date: 2026-12-18
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261218_003"
down_revision: Union[str, None] = "20261218_002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    verification = sa.Enum(
        "verified",
        "incomplete",
        "unverified",
        "synthetic_demo",
        name="data_verification_status",
        create_type=False,
    )
    gender = sa.Enum(
        "men",
        "women",
        "mixed",
        "unknown",
        name="gender",
        create_type=False,
    )

    op.drop_constraint("teams_name_key", "teams", type_="unique")
    op.create_unique_constraint("uq_team_name_gender", "teams", ["name", "gender"])
    op.drop_constraint("competitions_name_key", "competitions", type_="unique")
    op.create_unique_constraint(
        "uq_competition_name_gender",
        "competitions",
        ["name", "gender"],
    )
    op.alter_column("teams", "team_type", server_default=None)

    op.add_column(
        "matches",
        sa.Column("gender", gender, nullable=False, server_default="unknown"),
    )
    op.add_column("matches", sa.Column("result", sa.String(length=100), nullable=True))
    op.add_column("matches", sa.Column("outcome_details", sa.JSON(), nullable=True))
    op.add_column("matches", sa.Column("winner_team_id", sa.Integer(), nullable=True))
    op.add_column("matches", sa.Column("player_of_match_id", sa.Integer(), nullable=True))
    op.add_column("matches", sa.Column("source_name", sa.String(length=200), nullable=True))
    op.add_column("matches", sa.Column("source_url", sa.String(length=1000), nullable=True))
    op.add_column("matches", sa.Column("source_revision", sa.Integer(), nullable=True))
    op.add_column(
        "matches",
        sa.Column("data_status", sa.String(length=32), nullable=False, server_default="unverified"),
    )
    op.add_column(
        "matches",
        sa.Column("data_updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_matches_winner_team_id",
        "matches",
        "teams",
        ["winner_team_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_matches_player_of_match_id",
        "matches",
        "players",
        ["player_of_match_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.alter_column("matches", "gender", server_default=None)
    op.alter_column("matches", "data_status", server_default=None)

    op.add_column(
        "player_profiles",
        sa.Column("profile_image_url", sa.String(length=1000), nullable=True),
    )
    op.add_column(
        "player_profiles",
        sa.Column("career_debut_match_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_player_profiles_career_debut_match_id",
        "player_profiles",
        "matches",
        ["career_debut_match_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column("batting_innings", sa.Column("source_url", sa.String(length=1000), nullable=True))
    op.add_column("bowling_innings", sa.Column("balls_bowled", sa.Integer(), nullable=True))
    op.add_column("bowling_innings", sa.Column("source_url", sa.String(length=1000), nullable=True))
    op.alter_column(
        "player_career_statistics",
        "best_bowling_overs",
        existing_type=sa.Integer(),
        type_=sa.Float(),
        postgresql_using="best_bowling_overs::double precision",
    )
    op.add_column(
        "player_career_statistics",
        sa.Column("best_bowling_runs", sa.Integer(), nullable=True),
    )

    op.add_column("import_batches", sa.Column("dataset_key", sa.String(length=500), nullable=True))
    op.create_index("ix_import_batches_dataset_key", "import_batches", ["dataset_key"], unique=True)
    op.add_column(
        "import_batches",
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("import_batches", sa.Column("last_error", sa.Text(), nullable=True))
    op.add_column(
        "import_batches",
        sa.Column("freshness_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.alter_column("import_batches", "retry_count", server_default=None)

    op.create_table(
        "player_source_identities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=False),
        sa.Column("source_id", sa.String(length=255), nullable=False),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("display_name", sa.String(length=200), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_name", "source_id", name="uq_player_source_identity"),
    )
    op.create_index(
        "ix_player_source_identities_player_id",
        "player_source_identities",
        ["player_id"],
    )

    op.create_table(
        "delivery_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("batting_team_id", sa.Integer(), nullable=True),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("delivery_number", sa.Integer(), nullable=False),
        sa.Column("batter_id", sa.Integer(), nullable=True),
        sa.Column("bowler_id", sa.Integer(), nullable=True),
        sa.Column("non_striker_id", sa.Integer(), nullable=True),
        sa.Column("batter_runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_detail", sa.JSON(), nullable=True),
        sa.Column("wicket_detail", sa.JSON(), nullable=True),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.CheckConstraint("innings_number > 0", name="ck_delivery_positive_innings"),
        sa.CheckConstraint(
            "over_number >= 0 AND delivery_number > 0",
            name="ck_delivery_positive_position",
        ),
        sa.CheckConstraint(
            "batter_runs >= 0 AND total_runs >= 0",
            name="ck_delivery_nonnegative_runs",
        ),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["batting_team_id"], ["teams.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["batter_id"], ["players.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["bowler_id"], ["players.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["non_striker_id"], ["players.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "match_id",
            "innings_number",
            "over_number",
            "delivery_number",
            name="uq_delivery_match_position",
        ),
    )
    op.create_index("ix_delivery_events_match_id", "delivery_events", ["match_id"])

    op.create_table(
        "match_innings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("batting_team_id", sa.Integer(), nullable=True),
        sa.Column("total_runs", sa.Integer(), nullable=False),
        sa.Column("wickets", sa.Integer(), nullable=False),
        sa.Column("legal_balls", sa.Integer(), nullable=False),
        sa.Column("extras", sa.Integer(), nullable=False),
        sa.Column("is_super_over", sa.Boolean(), nullable=False),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.CheckConstraint(
            "innings_number > 0 AND total_runs >= 0 AND wickets >= 0 AND legal_balls >= 0",
            name="ck_match_innings_nonnegative",
        ),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["batting_team_id"], ["teams.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "innings_number", name="uq_match_innings_number"),
    )
    op.create_index("ix_match_innings_match_id", "match_innings", ["match_id"])

    op.create_table(
        "partnerships",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.Integer(), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("partnership_number", sa.Integer(), nullable=False),
        sa.Column("player_a_id", sa.Integer(), nullable=True),
        sa.Column("player_b_id", sa.Integer(), nullable=True),
        sa.Column("runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("balls", sa.Integer(), nullable=True),
        sa.Column("wickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("data_status", verification, nullable=False),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.CheckConstraint(
            "partnership_number > 0 AND runs >= 0",
            name="ck_partnership_nonnegative",
        ),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["player_a_id"], ["players.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["player_b_id"], ["players.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "match_id",
            "innings_number",
            "partnership_number",
            name="uq_match_partnership",
        ),
    )
    op.create_index("ix_partnerships_match_id", "partnerships", ["match_id"])


def downgrade() -> None:
    op.drop_index("ix_partnerships_match_id", table_name="partnerships")
    op.drop_table("partnerships")
    op.drop_index("ix_match_innings_match_id", table_name="match_innings")
    op.drop_table("match_innings")
    op.drop_index("ix_delivery_events_match_id", table_name="delivery_events")
    op.drop_table("delivery_events")
    op.drop_index(
        "ix_player_source_identities_player_id",
        table_name="player_source_identities",
    )
    op.drop_table("player_source_identities")
    op.drop_column("import_batches", "freshness_at")
    op.drop_column("import_batches", "last_error")
    op.drop_column("import_batches", "retry_count")
    op.drop_index("ix_import_batches_dataset_key", table_name="import_batches")
    op.drop_column("import_batches", "dataset_key")
    op.drop_column("player_career_statistics", "best_bowling_runs")
    op.alter_column(
        "player_career_statistics",
        "best_bowling_overs",
        existing_type=sa.Float(),
        type_=sa.Integer(),
        postgresql_using="round(best_bowling_overs)::integer",
    )
    op.drop_column("bowling_innings", "source_url")
    op.drop_column("bowling_innings", "balls_bowled")
    op.drop_column("batting_innings", "source_url")
    op.drop_constraint(
        "fk_player_profiles_career_debut_match_id",
        "player_profiles",
        type_="foreignkey",
    )
    op.drop_column("player_profiles", "career_debut_match_id")
    op.drop_column("player_profiles", "profile_image_url")
    op.drop_constraint("fk_matches_player_of_match_id", "matches", type_="foreignkey")
    op.drop_constraint("fk_matches_winner_team_id", "matches", type_="foreignkey")
    op.drop_column("matches", "data_updated_at")
    op.drop_column("matches", "data_status")
    op.drop_column("matches", "source_revision")
    op.drop_column("matches", "source_url")
    op.drop_column("matches", "source_name")
    op.drop_column("matches", "player_of_match_id")
    op.drop_column("matches", "winner_team_id")
    op.drop_column("matches", "outcome_details")
    op.drop_column("matches", "result")
    op.drop_column("matches", "gender")
    op.drop_constraint("uq_competition_name_gender", "competitions", type_="unique")
    op.create_unique_constraint("competitions_name_key", "competitions", ["name"])
    op.drop_constraint("uq_team_name_gender", "teams", type_="unique")
    op.create_unique_constraint("teams_name_key", "teams", ["name"])
    op.alter_column("teams", "team_type", server_default="other")
