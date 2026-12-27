"""Initial Krikbuzz Live schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-26 23:40:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(length=40), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.Enum("FAN", "ADMIN", name="user_role", native_enum=False), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("total_points", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "matches",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("format", sa.String(length=24), nullable=False, server_default="T10"),
        sa.Column("venue", sa.String(length=160), nullable=False),
        sa.Column("series", sa.String(length=120), nullable=False, server_default="Krikbuzz Premier Series"),
        sa.Column("team_a_name", sa.String(length=80), nullable=False),
        sa.Column("team_a_code", sa.String(length=8), nullable=False),
        sa.Column("team_a_color", sa.String(length=16), nullable=False, server_default="#00E676"),
        sa.Column("team_a_squad", sa.JSON(), nullable=False),
        sa.Column("team_b_name", sa.String(length=80), nullable=False),
        sa.Column("team_b_code", sa.String(length=8), nullable=False),
        sa.Column("team_b_color", sa.String(length=16), nullable=False, server_default="#38BDF8"),
        sa.Column("team_b_squad", sa.JSON(), nullable=False),
        sa.Column("overs_per_innings", sa.Integer(), nullable=False, server_default="10"),
        sa.Column(
            "status",
            sa.Enum("UPCOMING", "LIVE", "INNINGS_BREAK", "COMPLETED", name="match_status", native_enum=False),
            nullable=False,
        ),
        sa.Column("current_innings", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("cycle_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("last_seq", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("target_runs", sa.Integer(), nullable=True),
        sa.Column("result_text", sa.Text(), nullable=True),
        sa.Column("winner_code", sa.String(length=8), nullable=True),
        sa.Column("is_auto_simulated", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("toss_text", sa.String(length=180), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_matches_status", "matches", ["status"], unique=False)

    op.create_table(
        "innings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("cycle_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("batting_team_name", sa.String(length=80), nullable=False),
        sa.Column("batting_team_code", sa.String(length=8), nullable=False),
        sa.Column("bowling_team_name", sa.String(length=80), nullable=False),
        sa.Column("bowling_team_code", sa.String(length=8), nullable=False),
        sa.Column("total_runs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("legal_balls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_wides", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_noballs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_byes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras_legbyes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fours", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sixes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("striker_name", sa.String(length=80), nullable=False),
        sa.Column("non_striker_name", sa.String(length=80), nullable=False),
        sa.Column("current_bowler_name", sa.String(length=80), nullable=False),
        sa.Column("previous_bowler_name", sa.String(length=80), nullable=True),
        sa.Column("next_batter_index", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("next_bowler_index", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "cycle_number", "innings_number", name="uq_innings_match_cycle_number"),
    )
    op.create_index("ix_innings_match_id", "innings", ["match_id"], unique=False)

    op.create_table(
        "balls",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("innings_id", sa.Integer(), nullable=False),
        sa.Column("cycle_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("ball_in_over", sa.Integer(), nullable=False),
        sa.Column("over_label", sa.String(length=16), nullable=False),
        sa.Column("batter_name", sa.String(length=80), nullable=False),
        sa.Column("non_striker_name", sa.String(length=80), nullable=False),
        sa.Column("bowler_name", sa.String(length=80), nullable=False),
        sa.Column("runs_batter", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("runs_extras", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("runs_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_legal", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "extra_type",
            sa.Enum("NONE", "WIDE", "NO_BALL", "BYE", "LEG_BYE", name="extra_type", native_enum=False),
            nullable=False,
        ),
        sa.Column("is_four", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_six", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_wicket", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("wicket_type", sa.String(length=40), nullable=True),
        sa.Column("dismissed_batter", sa.String(length=80), nullable=True),
        sa.Column("bowler_credited_wicket", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("short_label", sa.String(length=12), nullable=False),
        sa.Column("description", sa.String(length=240), nullable=False),
        sa.Column("team_runs_after", sa.Integer(), nullable=False),
        sa.Column("team_wickets_after", sa.Integer(), nullable=False),
        sa.Column("overs_after", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["innings_id"], ["innings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
    )
    op.create_index("ix_balls_match_id", "balls", ["match_id"], unique=False)
    op.create_index("ix_balls_innings_id", "balls", ["innings_id"], unique=False)
    op.create_index("ix_balls_seq", "balls", ["seq"], unique=False)
    op.create_index(
        "ix_balls_match_cycle_innings_over",
        "balls",
        ["match_id", "cycle_number", "innings_number", "over_number"],
        unique=False,
    )

    op.create_table(
        "commentaries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("ball_id", sa.Integer(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=24), nullable=False, server_default="fallback"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["ball_id"], ["balls.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ball_id"),
        sa.UniqueConstraint("match_id", "seq", name="uq_commentary_match_seq"),
    )
    op.create_index("ix_commentaries_match_id", "commentaries", ["match_id"], unique=False)
    op.create_index("ix_commentaries_seq", "commentaries", ["seq"], unique=False)

    op.create_table(
        "predictions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("cycle_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("innings_number", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("bucket", sa.String(length=8), nullable=False),
        sa.Column(
            "status",
            sa.Enum("PENDING", "SETTLED", name="prediction_status", native_enum=False),
            nullable=False,
        ),
        sa.Column("actual_runs", sa.Integer(), nullable=True),
        sa.Column("actual_bucket", sa.String(length=8), nullable=True),
        sa.Column("points_awarded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("settled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "match_id",
            "cycle_number",
            "innings_number",
            "over_number",
            name="uq_prediction_user_match_cycle_innings_over",
        ),
    )
    op.create_index("ix_predictions_user_id", "predictions", ["user_id"], unique=False)
    op.create_index("ix_predictions_match_id", "predictions", ["match_id"], unique=False)
    op.create_index("ix_predictions_status", "predictions", ["status"], unique=False)

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("match_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(length=40), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("moderation_source", sa.String(length=24), nullable=False, server_default="local"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["match_id"], ["matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chat_messages_match_id", "chat_messages", ["match_id"], unique=False)
    op.create_index("ix_chat_messages_user_id", "chat_messages", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("predictions")
    op.drop_table("commentaries")
    op.drop_table("balls")
    op.drop_table("innings")
    op.drop_table("matches")
    op.drop_table("users")
