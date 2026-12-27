export type UserRole = "FAN" | "ADMIN";

export interface User {
  id: string;
  username: string;
  email: string;
  role: UserRole;
  total_points: number;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface UserProfileResponse {
  user: User;
  total_predictions: number;
  settled_predictions: number;
  exact_hits: number;
  adjacent_hits: number;
  accuracy_pct: number;
  recent_predictions: {
    id: string;
    match_id: string;
    innings_number: number;
    over_number: number;
    bucket: string;
    actual_runs: number | null;
    actual_bucket: string | null;
    points_awarded: number;
    status: string;
    created_at: string;
  }[];
}

export interface InningsSummary {
  innings_number: number;
  batting_team_name: string;
  batting_team_code: string;
  bowling_team_name: string;
  bowling_team_code: string;
  total_runs: number;
  wickets: number;
  legal_balls: number;
  overs: string;
  run_rate: number;
  extras_total: number;
  extras_wides: number;
  extras_noballs: number;
  extras_byes: number;
  extras_legbyes: number;
  fours: number;
  sixes: number;
  striker_name: string;
  non_striker_name: string;
  current_bowler_name: string;
  is_completed: boolean;
}

export interface BatterStat {
  name: string;
  runs: number;
  balls: number;
  fours: number;
  sixes: number;
  strike_rate: number;
  is_striker: boolean;
  is_out: boolean;
  dismissal_text: string | null;
}

export interface BowlerStat {
  name: string;
  overs: string;
  maidens: number;
  runs: number;
  wickets: number;
  economy: number;
  is_current: boolean;
}

export interface OverSummary {
  innings_number: number;
  over_number: number;
  runs: number;
  wickets: number;
  balls: string[];
  is_completed: boolean;
  cumulative_runs: number;
}

export interface Partnership {
  batter_one: string;
  batter_two: string;
  runs: number;
  balls: number;
  wicket_number: number;
  is_current: boolean;
}

export interface MatchSummary {
  id: string;
  title: string;
  format: string;
  venue: string;
  series: string;
  status: "UPCOMING" | "LIVE" | "INNINGS_BREAK" | "COMPLETED";
  team_a_name: string;
  team_a_code: string;
  team_a_color: string;
  team_b_name: string;
  team_b_code: string;
  team_b_color: string;
  overs_per_innings: number;
  current_innings: number;
  cycle_number: number;
  last_seq: number;
  target_runs: number | null;
  required_run_rate: number | null;
  result_text: string | null;
  winner_code: string | null;
  toss_text: string | null;
  is_auto_simulated: boolean;
  innings: InningsSummary[];
  active_over: number;
  updated_at: string;
}

export interface MatchDetail extends MatchSummary {
  current_batters: BatterStat[];
  current_bowler: BowlerStat | null;
  batting_card: BatterStat[];
  bowling_card: BowlerStat[];
  recent_overs: OverSummary[];
  partnerships: Partnership[];
  run_rate_progression: {
    over: number;
    innings1: number | null;
    innings2: number | null;
  }[];
}

export interface BallEvent {
  type: "ball";
  id: number;
  match_id: string;
  cycle_number: number;
  seq: number;
  innings_number: number;
  over_number: number;
  ball_in_over: number;
  over_label: string;
  batter_name: string;
  non_striker_name: string;
  bowler_name: string;
  runs_batter: number;
  runs_extras: number;
  runs_total: number;
  is_legal: boolean;
  extra_type: "NONE" | "WIDE" | "NO_BALL" | "BYE" | "LEG_BYE";
  is_four: boolean;
  is_six: boolean;
  is_wicket: boolean;
  wicket_type: string | null;
  dismissed_batter: string | null;
  short_label: string;
  description: string;
  team_runs_after: number;
  team_wickets_after: number;
  overs_after: string;
  commentary: string | null;
  commentary_source: string | null;
  created_at: string;
}

export interface BallsResponse {
  match_id: string;
  since: number;
  last_seq: number;
  count: number;
  balls: BallEvent[];
}

export type PredictionBucket = "0-5" | "6-10" | "11+";

export interface Prediction {
  id: string;
  user_id: string;
  match_id: string;
  cycle_number: number;
  innings_number: number;
  over_number: number;
  bucket: PredictionBucket;
  status: "PENDING" | "SETTLED";
  actual_runs: number | null;
  actual_bucket: string | null;
  points_awarded: number;
  created_at: string;
  settled_at: string | null;
}

export interface LeaderboardEntry {
  rank: number;
  user_id: string;
  username: string;
  points: number;
  exact_hits: number;
  adjacent_hits: number;
  total_predictions: number;
  settled_predictions: number;
}

export interface LeaderboardResponse {
  match_id: string;
  updated_at: string;
  entries: LeaderboardEntry[];
}

export interface ChatMessage {
  id: string;
  match_id: string;
  user_id: string;
  username: string;
  message: string;
  moderation_source: string;
  created_at: string;
}

export type ConnectionState = "connecting" | "live" | "reconnecting" | "offline";
