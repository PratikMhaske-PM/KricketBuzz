from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from app.models.ball import Ball, ExtraType

BUCKETS: tuple[str, ...] = ("0-5", "6-10", "11+")


def format_overs(legal_balls: int) -> str:
    """Format legal balls into cricket overs notation (e.g. 27 -> '4.3')."""
    if legal_balls < 0:
        raise ValueError("legal_balls cannot be negative")
    return f"{legal_balls // 6}.{legal_balls % 6}"


def calculate_run_rate(runs: int, legal_balls: int) -> float:
    if legal_balls <= 0:
        return 0.0
    return round((runs * 6.0) / legal_balls, 2)


def calculate_required_run_rate(
    target_runs: int | None,
    current_runs: int,
    total_legal_balls_allowed: int,
    legal_balls_bowled: int,
) -> float | None:
    if target_runs is None:
        return None
    runs_needed = target_runs - current_runs
    if runs_needed <= 0:
        return 0.0
    balls_remaining = total_legal_balls_allowed - legal_balls_bowled
    if balls_remaining <= 0:
        return None
    return round((runs_needed * 6.0) / balls_remaining, 2)


def runs_to_bucket(over_runs: int) -> str:
    """Map total runs scored in an over to the required prediction bucket."""
    if over_runs <= 5:
        return "0-5"
    if over_runs <= 10:
        return "6-10"
    return "11+"


def score_prediction(predicted_bucket: str, actual_bucket: str) -> int:
    """Score a prediction: exact=10, adjacent=3, otherwise=0."""
    if predicted_bucket not in BUCKETS or actual_bucket not in BUCKETS:
        raise ValueError(f"Invalid bucket values: {predicted_bucket}, {actual_bucket}")
    diff = abs(BUCKETS.index(predicted_bucket) - BUCKETS.index(actual_bucket))
    if diff == 0:
        return 10
    if diff == 1:
        return 3
    return 0


def current_active_over(legal_balls: int, overs_per_innings: int) -> int:
    """Return 1-indexed over number currently in progress (capped at overs_per_innings)."""
    if overs_per_innings <= 0:
        return 1
    return min((legal_balls // 6) + 1, overs_per_innings)


def is_over_locked(
    *,
    prediction_innings: int,
    prediction_over: int,
    current_innings: int,
    current_innings_legal_balls: int,
    match_status: str,
) -> bool:
    """
    Determine whether predictions for (prediction_innings, prediction_over) are locked.
    Rule: lock predictions at the beginning of the relevant over.
    """
    if match_status == "COMPLETED":
        return True
    if prediction_innings < current_innings:
        return True
    if prediction_innings > current_innings:
        return False
    # Same innings: the over beginning is current_legal_balls // 6 + 1
    started_over = (current_innings_legal_balls // 6) + 1
    return prediction_over <= started_over


@dataclass
class BatterAggregate:
    name: str
    runs: int = 0
    balls: int = 0
    fours: int = 0
    sixes: int = 0
    is_out: bool = False
    dismissal_text: str | None = None

    @property
    def strike_rate(self) -> float:
        if self.balls == 0:
            return 0.0
        return round((self.runs * 100.0) / self.balls, 1)


@dataclass
class BowlerAggregate:
    name: str
    legal_balls: int = 0
    runs: int = 0
    wickets: int = 0
    maidens: int = 0

    @property
    def overs(self) -> str:
        return format_overs(self.legal_balls)

    @property
    def economy(self) -> float:
        if self.legal_balls == 0:
            return 0.0
        return round((self.runs * 6.0) / self.legal_balls, 2)


def compute_batting_card(
    balls: Iterable[Ball],
    striker_name: str,
    non_striker_name: str,
    is_completed: bool,
) -> list[dict]:
    """Compute batting scorecard strictly from persisted Ball records."""
    order: list[str] = []
    stats: dict[str, BatterAggregate] = {}

    def ensure(name: str) -> BatterAggregate:
        if name not in stats:
            stats[name] = BatterAggregate(name=name)
            order.append(name)
        return stats[name]

    for ball in balls:
        batter = ensure(ball.batter_name)
        ensure(ball.non_striker_name)

        # Wides do NOT count as a ball faced by the batter.
        # No-balls, byes, leg-byes, and normal deliveries DO count as ball faced.
        if ball.extra_type != ExtraType.WIDE:
            batter.balls += 1

        batter.runs += ball.runs_batter
        if ball.is_four:
            batter.fours += 1
        if ball.is_six:
            batter.sixes += 1

        if ball.is_wicket:
            out_name = ball.dismissed_batter or ball.batter_name
            out_batter = ensure(out_name)
            out_batter.is_out = True
            w_type = ball.wicket_type or "out"
            if w_type == "run out":
                out_batter.dismissal_text = f"run out"
            elif w_type == "bowled":
                out_batter.dismissal_text = f"b {ball.bowler_name}"
            elif w_type == "lbw":
                out_batter.dismissal_text = f"lbw b {ball.bowler_name}"
            elif w_type == "stumped":
                out_batter.dismissal_text = f"st b {ball.bowler_name}"
            else:
                out_batter.dismissal_text = f"c & b {ball.bowler_name}" if w_type == "caught and bowled" else f"c sub b {ball.bowler_name}"

    if not is_completed:
        ensure(striker_name)
        ensure(non_striker_name)

    result: list[dict] = []
    for name in order:
        agg = stats[name]
        result.append(
            {
                "name": agg.name,
                "runs": agg.runs,
                "balls": agg.balls,
                "fours": agg.fours,
                "sixes": agg.sixes,
                "strike_rate": agg.strike_rate,
                "is_striker": (not is_completed and not agg.is_out and agg.name == striker_name),
                "is_out": agg.is_out,
                "dismissal_text": agg.dismissal_text if agg.is_out else "not out",
            }
        )
    return result


def compute_bowling_card(balls: Iterable[Ball], current_bowler_name: str, is_completed: bool) -> list[dict]:
    """Compute bowling figures strictly from persisted Ball records."""
    order: list[str] = []
    stats: dict[str, BowlerAggregate] = {}
    over_runs: dict[tuple[int, str], int] = defaultdict(int)
    over_legal_balls: dict[tuple[int, str], int] = defaultdict(int)

    def ensure(name: str) -> BowlerAggregate:
        if name not in stats:
            stats[name] = BowlerAggregate(name=name)
            order.append(name)
        return stats[name]

    for ball in balls:
        bowler = ensure(ball.bowler_name)
        if ball.is_legal:
            bowler.legal_balls += 1
            over_legal_balls[(ball.over_number, ball.bowler_name)] += 1

        # Byes and leg-byes are NOT charged to the bowler.
        charged_runs = ball.runs_total
        if ball.extra_type in (ExtraType.BYE, ExtraType.LEG_BYE):
            charged_runs = 0
        bowler.runs += charged_runs
        over_runs[(ball.over_number, ball.bowler_name)] += charged_runs

        if ball.is_wicket and ball.bowler_credited_wicket:
            bowler.wickets += 1

    for (over_num, bowler_name), legal_cnt in over_legal_balls.items():
        if legal_cnt == 6 and over_runs[(over_num, bowler_name)] == 0:
            stats[bowler_name].maidens += 1

    if not is_completed and current_bowler_name:
        ensure(current_bowler_name)

    return [
        {
            "name": stats[name].name,
            "overs": stats[name].overs,
            "maidens": stats[name].maidens,
            "runs": stats[name].runs,
            "wickets": stats[name].wickets,
            "economy": stats[name].economy,
            "is_current": (not is_completed and name == current_bowler_name),
        }
        for name in order
    ]


def compute_recent_overs(balls: Iterable[Ball], max_overs: int = 10) -> list[dict]:
    grouped: dict[tuple[int, int], list[Ball]] = defaultdict(list)
    for ball in balls:
        grouped[(ball.innings_number, ball.over_number)].append(ball)

    sorted_keys = sorted(grouped.keys())[-max_overs:]
    result: list[dict] = []
    for inn_num, over_num in sorted_keys:
        over_balls = sorted(grouped[(inn_num, over_num)], key=lambda b: b.seq)
        legal_count = sum(1 for b in over_balls if b.is_legal)
        result.append(
            {
                "innings_number": inn_num,
                "over_number": over_num,
                "runs": sum(b.runs_total for b in over_balls),
                "wickets": sum(1 for b in over_balls if b.is_wicket),
                "balls": [b.short_label for b in over_balls],
                "is_completed": legal_count >= 6,
                "cumulative_runs": over_balls[-1].team_runs_after,
            }
        )
    return result


def compute_partnerships(balls: Iterable[Ball]) -> list[dict]:
    """Compute batting partnerships for an innings from sequential balls."""
    ball_list = sorted(balls, key=lambda b: b.seq)
    if not ball_list:
        return []

    partnerships: list[dict] = []
    current_runs = 0
    current_balls = 0
    wicket_num = 1
    pair = (ball_list[0].batter_name, ball_list[0].non_striker_name)

    for idx, ball in enumerate(ball_list):
        if current_balls == 0 and current_runs == 0:
            pair = (ball.batter_name, ball.non_striker_name)

        current_runs += ball.runs_total
        if ball.extra_type != ExtraType.WIDE:
            current_balls += 1

        if ball.is_wicket:
            partnerships.append(
                {
                    "batter_one": pair[0],
                    "batter_two": pair[1],
                    "runs": current_runs,
                    "balls": current_balls,
                    "wicket_number": wicket_num,
                    "is_current": False,
                }
            )
            wicket_num += 1
            current_runs = 0
            current_balls = 0
        elif idx == len(ball_list) - 1:
            partnerships.append(
                {
                    "batter_one": pair[0],
                    "batter_two": pair[1],
                    "runs": current_runs,
                    "balls": current_balls,
                    "wicket_number": wicket_num,
                    "is_current": True,
                }
            )

    return partnerships
