import random
from dataclasses import dataclass

from app.models.ball import ExtraType
from app.models.innings import Innings
from app.models.match import Match, MatchStatus
from app.services.scoring_service import format_overs

WICKET_TYPES = ["caught", "bowled", "lbw", "caught", "stumped", "run out"]

OUTCOME_WEIGHTS: list[tuple[str, int]] = [
    ("0", 29),
    ("1", 31),
    ("2", 10),
    ("3", 2),
    ("4", 12),
    ("6", 6),
    ("W", 5),
    ("WD", 2),
    ("NB", 1),
    ("B", 1),
    ("LB", 1),
]


@dataclass
class DeliverySpec:
    outcome_code: str
    runs_batter: int
    runs_extras: int
    is_legal: bool
    extra_type: ExtraType
    is_four: bool
    is_six: bool
    is_wicket: bool
    wicket_type: str | None
    bowler_credited_wicket: bool
    short_label: str
    description_template: str


def choose_random_outcome(rng: random.Random | None = None) -> str:
    generator = rng or random
    outcomes = [item[0] for item in OUTCOME_WEIGHTS]
    weights = [item[1] for item in OUTCOME_WEIGHTS]
    return generator.choices(outcomes, weights=weights, k=1)[0]


def build_delivery_spec(outcome_code: str, rng: random.Random | None = None) -> DeliverySpec:
    """Translate an outcome code into complete legal/illegal cricket delivery attributes."""
    generator = rng or random
    code = outcome_code.upper().strip()

    if code == "0":
        return DeliverySpec(
            outcome_code="0",
            runs_batter=0,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="0",
            description_template="{bowler} to {batter}, no run. Good disciplined line.",
        )
    if code == "1":
        return DeliverySpec(
            outcome_code="1",
            runs_batter=1,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="1",
            description_template="{bowler} to {batter}, 1 run. Nudged into the gap for a quick single.",
        )
    if code == "2":
        return DeliverySpec(
            outcome_code="2",
            runs_batter=2,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="2",
            description_template="{bowler} to {batter}, 2 runs. Well placed in the outfield, brisk running.",
        )
    if code == "3":
        return DeliverySpec(
            outcome_code="3",
            runs_batter=3,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="3",
            description_template="{bowler} to {batter}, 3 runs. Chased down right before the rope!",
        )
    if code == "4":
        return DeliverySpec(
            outcome_code="4",
            runs_batter=4,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=True,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="4",
            description_template="{bowler} to {batter}, FOUR! Cracked cleanly to the boundary rope.",
        )
    if code == "6":
        return DeliverySpec(
            outcome_code="6",
            runs_batter=6,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=False,
            is_six=True,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="6",
            description_template="{bowler} to {batter}, SIX! Launched high into the night sky!",
        )
    if code == "W":
        w_type = generator.choice(WICKET_TYPES)
        credited = w_type != "run out"
        return DeliverySpec(
            outcome_code="W",
            runs_batter=0,
            runs_extras=0,
            is_legal=True,
            extra_type=ExtraType.NONE,
            is_four=False,
            is_six=False,
            is_wicket=True,
            wicket_type=w_type,
            bowler_credited_wicket=credited,
            short_label="W",
            description_template=f"{{bowler}} to {{batter}}, OUT ({w_type})! Big breakthrough!",
        )
    if code == "WD":
        return DeliverySpec(
            outcome_code="WD",
            runs_batter=0,
            runs_extras=1,
            is_legal=False,
            extra_type=ExtraType.WIDE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label="1wd",
            description_template="{bowler} to {batter}, 1 wide. Strays outside the tramline.",
        )
    if code == "NB":
        extra_bat = generator.choices([0, 1, 4], weights=[5, 3, 2], k=1)[0]
        label = f"{1 + extra_bat}nb"
        return DeliverySpec(
            outcome_code="NB",
            runs_batter=extra_bat,
            runs_extras=1,
            is_legal=False,
            extra_type=ExtraType.NO_BALL,
            is_four=(extra_bat == 4),
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label=label,
            description_template=(
                f"{{bowler}} to {{batter}}, NO BALL (+{extra_bat} off the bat)! Overstepped the line."
            ),
        )
    if code == "B":
        bye_runs = generator.choices([1, 2], weights=[8, 2], k=1)[0]
        return DeliverySpec(
            outcome_code="B",
            runs_batter=0,
            runs_extras=bye_runs,
            is_legal=True,
            extra_type=ExtraType.BYE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label=f"{bye_runs}b",
            description_template=f"{{bowler}} to {{batter}}, {bye_runs} bye(s). Past the keeper safely.",
        )
    if code == "LB":
        lb_runs = generator.choices([1, 2], weights=[8, 2], k=1)[0]
        return DeliverySpec(
            outcome_code="LB",
            runs_batter=0,
            runs_extras=lb_runs,
            is_legal=True,
            extra_type=ExtraType.LEG_BYE,
            is_four=False,
            is_six=False,
            is_wicket=False,
            wicket_type=None,
            bowler_credited_wicket=False,
            short_label=f"{lb_runs}lb",
            description_template=f"{{bowler}} to {{batter}}, {lb_runs} leg bye(s). Deflected off the pad.",
        )

    raise ValueError(f"Unsupported delivery outcome code: {outcome_code}")


@dataclass
class AppliedDeliveryResult:
    over_number: int
    ball_in_over: int
    over_label: str
    runs_total: int
    batter_name: str
    non_striker_name: str
    bowler_name: str
    dismissed_batter: str | None
    description: str
    over_completed: bool
    innings_completed: bool
    match_completed: bool


def apply_delivery_to_state(
    match: Match,
    innings: Innings,
    batting_squad: list[str],
    bowling_squad: list[str],
    spec: DeliverySpec,
) -> AppliedDeliveryResult:
    """
    Mutate `innings` and `match` state in-memory according to official cricket rules.
    Caller persists all changes inside a single DB transaction.
    """
    if innings.is_completed:
        raise ValueError("Cannot apply delivery to a completed innings.")

    pre_legal_balls = innings.legal_balls
    over_number = (pre_legal_balls // 6) + 1

    batter_name = innings.striker_name
    non_striker_name = innings.non_striker_name
    bowler_name = innings.current_bowler_name

    runs_total = spec.runs_batter + spec.runs_extras

    # Update innings totals
    innings.total_runs += runs_total
    innings.extras_total += spec.runs_extras
    if spec.extra_type == ExtraType.WIDE:
        innings.extras_wides += spec.runs_extras
    elif spec.extra_type == ExtraType.NO_BALL:
        innings.extras_noballs += spec.runs_extras
    elif spec.extra_type == ExtraType.BYE:
        innings.extras_byes += spec.runs_extras
    elif spec.extra_type == ExtraType.LEG_BYE:
        innings.extras_legbyes += spec.runs_extras

    if spec.is_four:
        innings.fours += 1
    if spec.is_six:
        innings.sixes += 1

    if spec.is_legal:
        innings.legal_balls += 1
        ball_in_over = ((innings.legal_balls - 1) % 6) + 1
        over_label = f"{over_number - 1}.{ball_in_over}"
    else:
        ball_in_over = pre_legal_balls % 6
        over_label = f"{over_number - 1}.{ball_in_over}*"

    dismissed_batter: str | None = None
    if spec.is_wicket:
        innings.wickets += 1
        dismissed_batter = batter_name
        # Bring in the next batter if wickets remain (< 10 and squad available)
        if innings.wickets < 10 and innings.next_batter_index < len(batting_squad):
            innings.striker_name = batting_squad[innings.next_batter_index]
            innings.next_batter_index += 1

    # Rotate strike on odd running runs (bat runs + byes + leg byes, excluding the 1 penalty run on WD/NB)
    running_runs = spec.runs_batter
    if spec.extra_type in (ExtraType.BYE, ExtraType.LEG_BYE):
        running_runs += spec.runs_extras
    if running_runs % 2 == 1 and not spec.is_wicket:
        innings.striker_name, innings.non_striker_name = (
            innings.non_striker_name,
            innings.striker_name,
        )

    over_completed = spec.is_legal and (innings.legal_balls % 6 == 0)

    max_legal_balls = match.overs_per_innings * 6
    target_reached = (
        innings.innings_number == 2
        and match.target_runs is not None
        and innings.total_runs >= match.target_runs
    )
    all_out = innings.wickets >= min(10, max(len(batting_squad) - 1, 1))
    overs_finished = innings.legal_balls >= max_legal_balls

    innings_completed = target_reached or all_out or overs_finished
    match_completed = False

    if over_completed and not innings_completed:
        # Swap strike at end of over
        innings.striker_name, innings.non_striker_name = (
            innings.non_striker_name,
            innings.striker_name,
        )
        # Rotate bowler (use the last 5 players as bowling attack, never repeating consecutively)
        bowling_pool = bowling_squad[-5:] if len(bowling_squad) >= 5 else bowling_squad
        if bowling_pool:
            candidate = bowling_pool[innings.next_bowler_index % len(bowling_pool)]
            if candidate == innings.current_bowler_name and len(bowling_pool) > 1:
                innings.next_bowler_index += 1
                candidate = bowling_pool[innings.next_bowler_index % len(bowling_pool)]
            innings.previous_bowler_name = innings.current_bowler_name
            innings.current_bowler_name = candidate
            innings.next_bowler_index += 1

    if innings_completed:
        innings.is_completed = True
        if innings.innings_number == 1:
            match.target_runs = innings.total_runs + 1
            match.current_innings = 2
            match.status = MatchStatus.LIVE
        else:
            match_completed = True
            match.status = MatchStatus.COMPLETED
            target = match.target_runs or 1
            first_innings_score = target - 1
            if innings.total_runs >= target:
                wickets_left = 10 - innings.wickets
                balls_left = max_legal_balls - innings.legal_balls
                match.winner_code = innings.batting_team_code
                match.result_text = (
                    f"{innings.batting_team_name} won by {wickets_left} wickets "
                    f"({balls_left} balls remaining)"
                )
            elif innings.total_runs < first_innings_score:
                margin = first_innings_score - innings.total_runs
                match.winner_code = innings.bowling_team_code
                match.result_text = f"{innings.bowling_team_name} won by {margin} runs"
            else:
                match.winner_code = "TIE"
                match.result_text = "Match tied! What a thriller!"

    description = spec.description_template.format(
        bowler=bowler_name,
        batter=batter_name,
    )
    if spec.is_wicket and dismissed_batter:
        description = (
            f"{bowler_name} to {batter_name}, OUT ({spec.wicket_type})! "
            f"{dismissed_batter} departs at {innings.total_runs}/{innings.wickets} ({format_overs(innings.legal_balls)})."
        )

    return AppliedDeliveryResult(
        over_number=over_number,
        ball_in_over=ball_in_over,
        over_label=over_label,
        runs_total=runs_total,
        batter_name=batter_name,
        non_striker_name=non_striker_name,
        bowler_name=bowler_name,
        dismissed_batter=dismissed_batter,
        description=description,
        over_completed=over_completed,
        innings_completed=innings_completed,
        match_completed=match_completed,
    )
