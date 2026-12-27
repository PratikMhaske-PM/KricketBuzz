import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import case, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.redis import redis_manager
from app.models.ball import Ball, ExtraType
from app.models.commentary import Commentary
from app.models.innings import Innings
from app.models.match import Match, MatchStatus
from app.schemas.ball import BallOut
from app.schemas.match import (
    InningsSummaryOut,
    MatchDetailOut,
    MatchSummaryOut,
)
from app.services.ai_service import ai_service
from app.services.cricket_engine import (
    apply_delivery_to_state,
    build_delivery_spec,
    choose_random_outcome,
)
from app.services.prediction_service import settle_over_predictions
from app.services.scoring_service import (
    calculate_required_run_rate,
    calculate_run_rate,
    compute_batting_card,
    compute_bowling_card,
    compute_partnerships,
    compute_recent_overs,
    current_active_over,
    format_overs,
)

logger = logging.getLogger(__name__)

DEMO_SQUAD_IND = [
    "Rohit Sharma",
    "Virat Kohli",
    "Suryakumar Yadav",
    "Rishabh Pant",
    "Hardik Pandya",
    "Ravindra Jadeja",
    "Axar Patel",
    "Kuldeep Yadav",
    "Jasprit Bumrah",
    "Mohammed Siraj",
    "Arshdeep Singh",
]

DEMO_SQUAD_AUS = [
    "Travis Head",
    "David Warner",
    "Mitchell Marsh",
    "Glenn Maxwell",
    "Marcus Stoinis",
    "Tim David",
    "Matthew Wade",
    "Pat Cummins",
    "Mitchell Starc",
    "Adam Zampa",
    "Josh Hazlewood",
]

ENG_SQUAD = [
    "Phil Salt",
    "Jos Buttler",
    "Will Jacks",
    "Jonny Bairstow",
    "Harry Brook",
    "Liam Livingstone",
    "Sam Curran",
    "Adil Rashid",
    "Jofra Archer",
    "Mark Wood",
    "Reece Topley",
]

SA_SQUAD = [
    "Quinton de Kock",
    "Reeza Hendricks",
    "Aiden Markram",
    "Heinrich Klaasen",
    "David Miller",
    "Tristan Stubbs",
    "Marco Jansen",
    "Keshav Maharaj",
    "Kagiso Rabada",
    "Anrich Nortje",
    "Tabraiz Shamsi",
]

NZ_SQUAD = [
    "Finn Allen",
    "Devon Conway",
    "Kane Williamson",
    "Daryl Mitchell",
    "Glenn Phillips",
    "Jimmy Neesham",
    "Mitchell Santner",
    "Tim Southee",
    "Trent Boult",
    "Lockie Ferguson",
    "Ish Sodhi",
]

PAK_SQUAD = [
    "Mohammad Rizwan",
    "Babar Azam",
    "Fakhar Zaman",
    "Usman Khan",
    "Iftikhar Ahmed",
    "Shadab Khan",
    "Imad Wasim",
    "Shaheen Afridi",
    "Naseem Shah",
    "Haris Rauf",
    "Mohammad Amir",
]


def _make_initial_innings(match: Match, cycle_number: int) -> list[Innings]:
    inn1 = Innings(
        match_id=match.id,
        cycle_number=cycle_number,
        innings_number=1,
        batting_team_name=match.team_a_name,
        batting_team_code=match.team_a_code,
        bowling_team_name=match.team_b_name,
        bowling_team_code=match.team_b_code,
        striker_name=match.team_a_squad[0],
        non_striker_name=match.team_a_squad[1],
        current_bowler_name=match.team_b_squad[-5] if len(match.team_b_squad) >= 5 else match.team_b_squad[-1],
        next_batter_index=2,
        next_bowler_index=1,
    )
    inn2 = Innings(
        match_id=match.id,
        cycle_number=cycle_number,
        innings_number=2,
        batting_team_name=match.team_b_name,
        batting_team_code=match.team_b_code,
        bowling_team_name=match.team_a_name,
        bowling_team_code=match.team_a_code,
        striker_name=match.team_b_squad[0],
        non_striker_name=match.team_b_squad[1],
        current_bowler_name=match.team_a_squad[-5] if len(match.team_a_squad) >= 5 else match.team_a_squad[-1],
        next_batter_index=2,
        next_bowler_index=1,
    )
    return [inn1, inn2]


async def ensure_seed_matches(db: AsyncSession) -> None:
    """Seed the primary auto-simulated `demo` match and secondary showcase matches."""
    seeds = [
        {
            "id": settings.DEMO_MATCH_ID,
            "title": "India vs Australia",
            "format": "T10",
            "venue": "Wankhede Stadium, Mumbai",
            "series": "Krikbuzz Champions Night",
            "team_a_name": "India",
            "team_a_code": "IND",
            "team_a_color": "#00E676",
            "team_a_squad": DEMO_SQUAD_IND,
            "team_b_name": "Australia",
            "team_b_code": "AUS",
            "team_b_color": "#FACC15",
            "team_b_squad": DEMO_SQUAD_AUS,
            "overs_per_innings": settings.DEMO_OVERS_PER_INNINGS,
            "status": MatchStatus.LIVE,
            "is_auto_simulated": True,
            "toss_text": "India won the toss and elected to bat first",
            "started_at": datetime.now(timezone.utc),
        },
        {
            "id": "eng-vs-sa",
            "title": "England vs South Africa",
            "format": "T20",
            "venue": "Lord's Cricket Ground, London",
            "series": "Super Sixes Global Cup",
            "team_a_name": "England",
            "team_a_code": "ENG",
            "team_a_color": "#38BDF8",
            "team_a_squad": ENG_SQUAD,
            "team_b_name": "South Africa",
            "team_b_code": "SA",
            "team_b_color": "#34D399",
            "team_b_squad": SA_SQUAD,
            "overs_per_innings": 20,
            "status": MatchStatus.UPCOMING,
            "is_auto_simulated": False,
            "toss_text": "Toss scheduled 30 mins before first ball",
            "started_at": None,
        },
        {
            "id": "nz-vs-pak",
            "title": "New Zealand vs Pakistan",
            "format": "T10",
            "venue": "Eden Park, Auckland",
            "series": "Pacific Derby Series",
            "team_a_name": "New Zealand",
            "team_a_code": "NZ",
            "team_a_color": "#94A3B8",
            "team_a_squad": NZ_SQUAD,
            "team_b_name": "Pakistan",
            "team_b_code": "PAK",
            "team_b_color": "#10B981",
            "team_b_squad": PAK_SQUAD,
            "overs_per_innings": 10,
            "status": MatchStatus.UPCOMING,
            "is_auto_simulated": False,
            "toss_text": "Toss awaited",
            "started_at": None,
        },
    ]

    created_any = False
    for cfg in seeds:
        existing = await db.execute(select(Match).where(Match.id == cfg["id"]))
        if existing.scalar_one_or_none() is None:
            match = Match(**cfg, cycle_number=1, current_innings=1, last_seq=0)
            db.add(match)
            await db.flush()
            for inn in _make_initial_innings(match, cycle_number=1):
                db.add(inn)
            created_any = True

    if created_any:
        await db.commit()


def _serialize_ball(ball: Ball, commentary: Commentary | None = None) -> BallOut:
    return BallOut(
        type="ball",
        id=ball.id,
        match_id=ball.match_id,
        cycle_number=ball.cycle_number,
        seq=ball.seq,
        innings_number=ball.innings_number,
        over_number=ball.over_number,
        ball_in_over=ball.ball_in_over,
        over_label=ball.over_label,
        batter_name=ball.batter_name,
        non_striker_name=ball.non_striker_name,
        bowler_name=ball.bowler_name,
        runs_batter=ball.runs_batter,
        runs_extras=ball.runs_extras,
        runs_total=ball.runs_total,
        is_legal=ball.is_legal,
        extra_type=ball.extra_type.value,
        is_four=ball.is_four,
        is_six=ball.is_six,
        is_wicket=ball.is_wicket,
        wicket_type=ball.wicket_type,
        dismissed_batter=ball.dismissed_batter,
        short_label=ball.short_label,
        description=ball.description,
        team_runs_after=ball.team_runs_after,
        team_wickets_after=ball.team_wickets_after,
        overs_after=ball.overs_after,
        commentary=commentary.text if commentary else None,
        commentary_source=commentary.source if commentary else None,
        created_at=ball.created_at,
    )


def _innings_to_schema(inn: Innings) -> InningsSummaryOut:
    return InningsSummaryOut(
        innings_number=inn.innings_number,
        batting_team_name=inn.batting_team_name,
        batting_team_code=inn.batting_team_code,
        bowling_team_name=inn.bowling_team_name,
        bowling_team_code=inn.bowling_team_code,
        total_runs=inn.total_runs,
        wickets=inn.wickets,
        legal_balls=inn.legal_balls,
        overs=format_overs(inn.legal_balls),
        run_rate=calculate_run_rate(inn.total_runs, inn.legal_balls),
        extras_total=inn.extras_total,
        extras_wides=inn.extras_wides,
        extras_noballs=inn.extras_noballs,
        extras_byes=inn.extras_byes,
        extras_legbyes=inn.extras_legbyes,
        fours=inn.fours,
        sixes=inn.sixes,
        striker_name=inn.striker_name,
        non_striker_name=inn.non_striker_name,
        current_bowler_name=inn.current_bowler_name,
        is_completed=inn.is_completed,
    )


async def _get_cycle_innings(db: AsyncSession, match: Match) -> list[Innings]:
    res = await db.execute(
        select(Innings)
        .where(Innings.match_id == match.id, Innings.cycle_number == match.cycle_number)
        .order_by(Innings.innings_number.asc())
    )
    return list(res.scalars().all())


def _build_match_summary(match: Match, innings_list: list[Innings]) -> MatchSummaryOut:
    current_inn = next(
        (i for i in innings_list if i.innings_number == match.current_innings),
        innings_list[0] if innings_list else None,
    )
    req_rr: float | None = None
    active_over = 1
    if current_inn:
        active_over = current_active_over(current_inn.legal_balls, match.overs_per_innings)
        if match.current_innings == 2 and match.target_runs is not None:
            req_rr = calculate_required_run_rate(
                match.target_runs,
                current_inn.total_runs,
                match.overs_per_innings * 6,
                current_inn.legal_balls,
            )

    return MatchSummaryOut(
        id=match.id,
        title=match.title,
        format=match.format,
        venue=match.venue,
        series=match.series,
        status=match.status.value,
        team_a_name=match.team_a_name,
        team_a_code=match.team_a_code,
        team_a_color=match.team_a_color,
        team_b_name=match.team_b_name,
        team_b_code=match.team_b_code,
        team_b_color=match.team_b_color,
        overs_per_innings=match.overs_per_innings,
        current_innings=match.current_innings,
        cycle_number=match.cycle_number,
        last_seq=match.last_seq,
        target_runs=match.target_runs,
        required_run_rate=req_rr,
        result_text=match.result_text,
        winner_code=match.winner_code,
        toss_text=match.toss_text,
        is_auto_simulated=match.is_auto_simulated,
        innings=[_innings_to_schema(i) for i in innings_list],
        active_over=active_over,
        updated_at=match.updated_at,
    )


async def list_matches(db: AsyncSession) -> list[MatchSummaryOut]:
    res = await db.execute(select(Match).order_by(Match.is_auto_simulated.desc(), Match.id.asc()))
    matches = list(res.scalars().all())
    if not matches:
        return []

    # Single batched query for all innings instead of N+1 round-trips
    match_ids = [m.id for m in matches]
    cycle_by_match = {m.id: m.cycle_number for m in matches}
    inn_res = await db.execute(
        select(Innings)
        .where(Innings.match_id.in_(match_ids))
        .order_by(Innings.match_id.asc(), Innings.innings_number.asc())
    )
    innings_by_match: dict[str, list[Innings]] = {mid: [] for mid in match_ids}
    for inn in inn_res.scalars().all():
        if inn.cycle_number == cycle_by_match.get(inn.match_id):
            innings_by_match[inn.match_id].append(inn)

    return [_build_match_summary(match, innings_by_match[match.id]) for match in matches]


async def get_match_detail(db: AsyncSession, match_id: str) -> MatchDetailOut:
    res = await db.execute(select(Match).where(Match.id == match_id))
    match = res.scalar_one_or_none()
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Match '{match_id}' not found.",
        )

    innings_list = await _get_cycle_innings(db, match)
    summary = _build_match_summary(match, innings_list)

    balls_res = await db.execute(
        select(Ball)
        .where(Ball.match_id == match.id, Ball.cycle_number == match.cycle_number)
        .order_by(Ball.seq.asc())
    )
    cycle_balls = list(balls_res.scalars().all())

    current_inn = next(
        (i for i in innings_list if i.innings_number == match.current_innings),
        innings_list[0] if innings_list else None,
    )
    current_balls = [b for b in cycle_balls if current_inn and b.innings_number == current_inn.innings_number]

    batting_card = (
        compute_batting_card(
            current_balls,
            current_inn.striker_name,
            current_inn.non_striker_name,
            current_inn.is_completed,
        )
        if current_inn
        else []
    )
    bowling_card = (
        compute_bowling_card(
            current_balls,
            current_inn.current_bowler_name,
            current_inn.is_completed,
        )
        if current_inn
        else []
    )
    current_batters = [
        b
        for b in batting_card
        if current_inn
        and not b["is_out"]
        and b["name"] in (current_inn.striker_name, current_inn.non_striker_name)
    ]
    current_bowler = next((b for b in bowling_card if b["is_current"]), None)
    recent_overs = compute_recent_overs(current_balls, max_overs=12)
    partnerships = compute_partnerships(current_balls)

    # Build over-by-over cumulative run progression for Recharts worm chart
    inn1_overs = compute_recent_overs(
        [b for b in cycle_balls if b.innings_number == 1],
        max_overs=match.overs_per_innings,
    )
    inn2_overs = compute_recent_overs(
        [b for b in cycle_balls if b.innings_number == 2],
        max_overs=match.overs_per_innings,
    )
    inn1_map = {o["over_number"]: o["cumulative_runs"] for o in inn1_overs}
    inn2_map = {o["over_number"]: o["cumulative_runs"] for o in inn2_overs}
    max_over_seen = max(list(inn1_map.keys()) + list(inn2_map.keys()) + [0])
    progression = [
        {
            "over": ov,
            "innings1": inn1_map.get(ov),
            "innings2": inn2_map.get(ov),
        }
        for ov in range(1, max_over_seen + 1)
    ]

    return MatchDetailOut(
        **summary.model_dump(),
        current_batters=current_batters,
        current_bowler=current_bowler,
        batting_card=batting_card,
        bowling_card=bowling_card,
        recent_overs=recent_overs,
        partnerships=partnerships,
        run_rate_progression=progression,
    )


async def get_balls_since(
    db: AsyncSession,
    match_id: str,
    since: int = 0,
    limit: int = 500,
) -> tuple[int, list[BallOut]]:
    match_res = await db.execute(select(Match).where(Match.id == match_id))
    match = match_res.scalar_one_or_none()
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Match '{match_id}' not found.",
        )

    stmt = (
        select(Ball)
        .options(selectinload(Ball.commentary))
        .where(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .limit(limit)
    )
    balls = list((await db.execute(stmt)).scalars().all())
    return match.last_seq, [_serialize_ball(b, b.commentary) for b in balls]


async def reset_match_cycle(
    db: AsyncSession,
    match_id: str,
    *,
    publish: bool = True,
) -> Match:
    """
    Start a fresh 2-innings cycle on the match while preserving strictly increasing `last_seq`
    and historical balls in PostgreSQL.
    """
    stmt = select(Match).where(Match.id == match_id)
    if db.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update()

    match = (await db.execute(stmt)).scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' not found.")

    match.cycle_number += 1
    match.current_innings = 1
    match.status = MatchStatus.LIVE
    match.target_runs = None
    match.result_text = None
    match.winner_code = None
    match.started_at = datetime.now(timezone.utc)
    match.completed_at = None

    for inn in _make_initial_innings(match, cycle_number=match.cycle_number):
        db.add(inn)

    await db.commit()
    await db.refresh(match)

    if publish:
        try:
            await redis_manager.publish_event(
                match_id,
                {
                    "type": "match_reset",
                    "match_id": match_id,
                    "cycle_number": match.cycle_number,
                    "last_seq": match.last_seq,
                },
            )
        except Exception as exc:
            logger.debug("Redis publish skipped on match reset: %s", exc)

    return match


async def simulate_single_ball(
    db: AsyncSession,
    match_id: str,
    *,
    outcome: str | None = None,
    publish: bool = True,
    enqueue_commentary: bool = True,
) -> BallOut:
    """
    Atomically simulate and persist a single cricket delivery with strictly increasing seq.
    Uses SELECT ... FOR UPDATE on PostgreSQL + UNIQUE(match_id, seq).
    """
    stmt = select(Match).where(Match.id == match_id)
    if db.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update()

    match = (await db.execute(stmt)).scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' not found.")

    if match.status == MatchStatus.UPCOMING:
        match.status = MatchStatus.LIVE
        match.started_at = datetime.now(timezone.utc)

    if match.status == MatchStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Match is completed. Reset match cycle to continue simulating.",
        )

    inn_res = await db.execute(
        select(Innings).where(
            Innings.match_id == match.id,
            Innings.cycle_number == match.cycle_number,
            Innings.innings_number == match.current_innings,
        )
    )
    innings = inn_res.scalar_one_or_none()
    if innings is None:
        raise HTTPException(status_code=500, detail="Active innings record missing.")

    batting_squad = match.team_a_squad if match.current_innings == 1 else match.team_b_squad
    bowling_squad = match.team_b_squad if match.current_innings == 1 else match.team_a_squad

    chosen_outcome = outcome.upper().strip() if outcome else choose_random_outcome()
    try:
        spec = build_delivery_spec(chosen_outcome)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    applied = apply_delivery_to_state(
        match=match,
        innings=innings,
        batting_squad=batting_squad,
        bowling_squad=bowling_squad,
        spec=spec,
    )

    if applied.match_completed:
        match.completed_at = datetime.now(timezone.utc)

    next_seq = match.last_seq + 1
    match.last_seq = next_seq

    ball = Ball(
        match_id=match.id,
        innings_id=innings.id,
        cycle_number=match.cycle_number,
        seq=next_seq,
        innings_number=innings.innings_number,
        over_number=applied.over_number,
        ball_in_over=applied.ball_in_over,
        over_label=applied.over_label,
        batter_name=applied.batter_name,
        non_striker_name=applied.non_striker_name,
        bowler_name=applied.bowler_name,
        runs_batter=spec.runs_batter,
        runs_extras=spec.runs_extras,
        runs_total=applied.runs_total,
        is_legal=spec.is_legal,
        extra_type=spec.extra_type,
        is_four=spec.is_four,
        is_six=spec.is_six,
        is_wicket=spec.is_wicket,
        wicket_type=spec.wicket_type,
        dismissed_batter=applied.dismissed_batter,
        bowler_credited_wicket=spec.bowler_credited_wicket,
        short_label=spec.short_label,
        description=applied.description,
        team_runs_after=innings.total_runs,
        team_wickets_after=innings.wickets,
        overs_after=format_overs(innings.legal_balls),
    )
    db.add(ball)
    await db.flush()

    settled_count = 0
    if applied.over_completed:
        settled_count = await settle_over_predictions(
            db,
            match_id=match.id,
            cycle_number=match.cycle_number,
            innings_number=innings.innings_number,
            over_number=applied.over_number,
        )

    await db.commit()

    ball_out = _serialize_ball(ball)
    event_payload = ball_out.model_dump(mode="json")

    if publish or enqueue_commentary:
        extra_events: list[dict] = []
        if publish and settled_count > 0:
            extra_events.append(
                {
                    "type": "leaderboard_update",
                    "match_id": match.id,
                    "settled_count": settled_count,
                    "innings_number": innings.innings_number,
                    "over_number": applied.over_number,
                }
            )
        commentary_job = (
            {
                "ball_id": ball.id,
                "match_id": match.id,
                "seq": ball.seq,
                "over_label": ball.over_label,
                "bowler_name": ball.bowler_name,
                "batter_name": ball.batter_name,
                "runs_batter": ball.runs_batter,
                "runs_extras": ball.runs_extras,
                "runs_total": ball.runs_total,
                "extra_type": ball.extra_type.value,
                "is_four": ball.is_four,
                "is_six": ball.is_six,
                "is_wicket": ball.is_wicket,
                "wicket_type": ball.wicket_type,
                "team_runs_after": ball.team_runs_after,
                "team_wickets_after": ball.team_wickets_after,
            }
            if enqueue_commentary
            else None
        )
        try:
            await redis_manager.publish_ball_bundle(
                match.id,
                ball_event=event_payload if publish else None,
                extra_events=extra_events,
                commentary_job=commentary_job,
            )
        except Exception as exc:
            logger.warning("Redis pipeline failed for ball seq=%s: %s", ball.seq, exc)

    return ball_out


async def answer_match_question(
    db: AsyncSession,
    match_id: str,
    question: str,
) -> str:
    """
    SQL-backed 'Ask the Match' engine.
    Computes all factual statistics directly from PostgreSQL — NEVER LLM guesses.
    Refuses unsupported questions politely.
    """
    match_res = await db.execute(select(Match).where(Match.id == match_id))
    match = match_res.scalar_one_or_none()
    if match is None:
        raise HTTPException(status_code=404, detail=f"Match '{match_id}' not found.")

    q = question.lower().strip()
    innings_list = await _get_cycle_innings(db, match)
    current_inn = next(
        (i for i in innings_list if i.innings_number == match.current_innings),
        innings_list[0] if innings_list else None,
    )
    if current_inn is None:
        return "No innings data is available for this match yet."

    # Check if any balls exist in the current cycle
    ball_count_res = await db.execute(
        select(func.count(Ball.id)).where(
            Ball.match_id == match.id,
            Ball.cycle_number == match.cycle_number,
        )
    )
    total_balls_in_match = int(ball_count_res.scalar_one() or 0)

    # 1. Top scorer (SQL aggregation across current cycle)
    if any(k in q for k in ("top scorer", "highest scorer", "most runs", "leading run", "best batter", "best batsman")):
        if total_balls_in_match == 0:
            return "No deliveries have been bowled yet, so there is no top scorer so far."
        row = (
            await db.execute(
                select(
                    Ball.batter_name,
                    func.coalesce(func.sum(Ball.runs_batter), 0).label("runs"),
                    func.coalesce(
                        func.sum(case((Ball.extra_type != ExtraType.WIDE, 1), else_=0)),
                        0,
                    ).label("balls"),
                )
                .where(Ball.match_id == match.id, Ball.cycle_number == match.cycle_number)
                .group_by(Ball.batter_name)
                .order_by(desc("runs"), "balls")
                .limit(1)
            )
        ).first()
        if not row:
            return "No batting data recorded yet."
        sr = round((int(row.runs) * 100.0) / int(row.balls), 1) if row.balls else 0.0
        answer = f"{row.batter_name} is the top scorer with {int(row.runs)} runs off {int(row.balls)} balls (SR {sr})."
        return await ai_service.polish_match_answer(question, answer)

    # 2. Highest wicket taker (SQL aggregation across current cycle)
    if any(k in q for k in ("highest wicket", "most wickets", "top bowler", "leading wicket", "best bowler", "wicket taker")):
        if total_balls_in_match == 0:
            return "No deliveries have been bowled yet, so no wickets have been taken."
        row = (
            await db.execute(
                select(
                    Ball.bowler_name,
                    func.coalesce(
                        func.sum(
                            case(
                                (Ball.is_wicket.is_(True) & Ball.bowler_credited_wicket.is_(True), 1),
                                else_=0,
                            )
                        ),
                        0,
                    ).label("wkts"),
                    func.coalesce(
                        func.sum(
                            case(
                                (Ball.extra_type.in_([ExtraType.BYE, ExtraType.LEG_BYE]), 0),
                                else_=Ball.runs_total,
                            )
                        ),
                        0,
                    ).label("runs_conceded"),
                    func.coalesce(
                        func.sum(case((Ball.is_legal.is_(True), 1), else_=0)),
                        0,
                    ).label("legal_balls"),
                )
                .where(Ball.match_id == match.id, Ball.cycle_number == match.cycle_number)
                .group_by(Ball.bowler_name)
                .order_by(desc("wkts"), "runs_conceded")
                .limit(1)
            )
        ).first()
        if not row or int(row.wkts) == 0:
            return "No bowler has taken a wicket credited to them in this match yet."
        answer = (
            f"{row.bowler_name} is the highest wicket taker with {int(row.wkts)} wicket(s) "
            f"for {int(row.runs_conceded)} runs in {format_overs(int(row.legal_balls))} overs."
        )
        return await ai_service.polish_match_answer(question, answer)

    # 3. Current run rate / required run rate
    if any(k in q for k in ("run rate", "crr", "rrr", "required rate", "scoring rate")):
        crr = calculate_run_rate(current_inn.total_runs, current_inn.legal_balls)
        answer = (
            f"{current_inn.batting_team_name}'s current run rate is {crr:.2f} "
            f"({current_inn.total_runs}/{current_inn.wickets} in {format_overs(current_inn.legal_balls)} overs)."
        )
        if match.current_innings == 2 and match.target_runs is not None:
            rrr = calculate_required_run_rate(
                match.target_runs,
                current_inn.total_runs,
                match.overs_per_innings * 6,
                current_inn.legal_balls,
            )
            if rrr is not None:
                answer += f" Required run rate is {rrr:.2f} to chase {match.target_runs}."
        return await ai_service.polish_match_answer(question, answer)

    # 4. Partnerships
    if "partnership" in q:
        inn_balls = list(
            (
                await db.execute(
                    select(Ball)
                    .where(
                        Ball.match_id == match.id,
                        Ball.cycle_number == match.cycle_number,
                        Ball.innings_number == current_inn.innings_number,
                    )
                    .order_by(Ball.seq.asc())
                )
            )
            .scalars()
            .all()
        )
        partnerships = compute_partnerships(inn_balls)
        if not partnerships:
            return "There is not enough ball-by-ball data yet to calculate partnerships."
        best = max(partnerships, key=lambda p: p["runs"])
        curr = partnerships[-1]
        answer = (
            f"The highest partnership in innings {current_inn.innings_number} is {best['runs']} runs "
            f"({best['balls']} balls) between {best['batter_one']} and {best['batter_two']}. "
            f"Current stand: {curr['runs']} off {curr['balls']} balls "
            f"({curr['batter_one']} & {curr['batter_two']})."
        )
        return await ai_service.polish_match_answer(question, answer)

    # 5. Current batter(s)
    if any(k in q for k in ("current batter", "current batsman", "who is batting", "at the crease", "striker", "batters")):
        if current_inn.is_completed and match.status == MatchStatus.COMPLETED:
            return f"The match is completed. {match.result_text or ''}".strip()
        inn_balls = list(
            (
                await db.execute(
                    select(Ball).where(
                        Ball.match_id == match.id,
                        Ball.cycle_number == match.cycle_number,
                        Ball.innings_number == current_inn.innings_number,
                    )
                )
            )
            .scalars()
            .all()
        )
        card = compute_batting_card(
            inn_balls, current_inn.striker_name, current_inn.non_striker_name, current_inn.is_completed
        )
        striker = next((b for b in card if b["name"] == current_inn.striker_name), None)
        non_striker = next((b for b in card if b["name"] == current_inn.non_striker_name), None)
        s_txt = f"{striker['name']} ({striker['runs']}* off {striker['balls']})" if striker else current_inn.striker_name
        ns_txt = f"{non_striker['name']} ({non_striker['runs']}* off {non_striker['balls']})" if non_striker else current_inn.non_striker_name
        answer = f"Currently batting for {current_inn.batting_team_name}: {s_txt} on strike and {ns_txt} at the non-striker's end."
        return await ai_service.polish_match_answer(question, answer)

    # 6. Current bowler
    if any(k in q for k in ("current bowler", "who is bowling", "bowler")):
        if match.status == MatchStatus.COMPLETED:
            return f"The match is completed. {match.result_text or ''}".strip()
        inn_balls = list(
            (
                await db.execute(
                    select(Ball).where(
                        Ball.match_id == match.id,
                        Ball.cycle_number == match.cycle_number,
                        Ball.innings_number == current_inn.innings_number,
                    )
                )
            )
            .scalars()
            .all()
        )
        card = compute_bowling_card(inn_balls, current_inn.current_bowler_name, current_inn.is_completed)
        bowler = next((b for b in card if b["name"] == current_inn.current_bowler_name), None)
        if bowler:
            answer = (
                f"{bowler['name']} is currently bowling with figures of "
                f"{bowler['wickets']}/{bowler['runs']} in {bowler['overs']} overs (econ {bowler['economy']})."
            )
        else:
            answer = f"{current_inn.current_bowler_name} is the current bowler."
        return await ai_service.polish_match_answer(question, answer)

    # 7. Total runs / score
    if any(k in q for k in ("total runs", "score", "how many runs", "target")):
        answer = (
            f"{current_inn.batting_team_name} are at {current_inn.total_runs}/{current_inn.wickets} "
            f"in {format_overs(current_inn.legal_balls)} overs."
        )
        if match.current_innings == 2 and match.target_runs is not None:
            needed = max(0, match.target_runs - current_inn.total_runs)
            answer += f" Target is {match.target_runs} ({needed} runs needed)."
        if match.result_text:
            answer += f" Result: {match.result_text}."
        return await ai_service.polish_match_answer(question, answer)

    # 8. Wickets
    if "wicket" in q:
        answer = (
            f"{current_inn.batting_team_name} have lost {current_inn.wickets} wicket(s) "
            f"in innings {current_inn.innings_number} ({format_overs(current_inn.legal_balls)} overs)."
        )
        return await ai_service.polish_match_answer(question, answer)

    # Unsupported question refusal (never fabricate answers!)
    return (
        "I can only answer verified live-match statistics from PostgreSQL: "
        "top scorer, highest wicket taker, total runs/score, wickets, current run rate, "
        "current batter, current bowler, and partnerships."
    )
