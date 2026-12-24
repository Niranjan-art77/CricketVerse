export type Gender = "men" | "women" | "mixed" | "unknown";
export type PlayerStatus = "active" | "retired" | "unknown";
export type PlayingRole =
  | "batter"
  | "bowler"
  | "all_rounder"
  | "wicket_keeper"
  | "wicket_keeper_batter"
  | "unknown";

export interface PlayerProfile {
  id: number;
  player_id: number;
  date_of_birth: string | null;
  birth_place: string | null;
  country_id: number | null;
  playing_role: PlayingRole;
  status: PlayerStatus;
  batting_style: string | null;
  bowling_style: string | null;
  biography: string | null;
  profile_image_url: string | null;
  external_ids: Record<string, string> | null;
}

export interface Player {
  id: number;
  full_name: string;
  short_name: string | null;
  gender: Gender;
  country_code: string | null;
  profile: PlayerProfile | null;
}

export interface PlayerStatistics {
  id: number;
  player_id: number;
  scope: "career" | "format" | "competition" | "season";
  format_id: number | null;
  competition_id: number | null;
  season_id: number | null;
  batting_matches: number | null;
  batting_innings: number | null;
  runs: number | null;
  highest_score: number | null;
  batting_average: number | null;
  batting_strike_rate: number | null;
  centuries: number | null;
  half_centuries: number | null;
  fours: number | null;
  sixes: number | null;
  not_outs: number | null;
  bowling_matches: number | null;
  bowling_innings: number | null;
  overs: number | null;
  maidens: number | null;
  runs_conceded: number | null;
  wickets: number | null;
  bowling_average: number | null;
  economy: number | null;
  bowling_strike_rate: number | null;
  best_bowling_overs: number | null;
  best_bowling_wickets: number | null;
  best_bowling_runs: number | null;
  five_wicket_hauls: number | null;
  catches: number | null;
  stumpings: number | null;
  run_outs: number | null;
  data_status: string;
  source_name: string | null;
  source_url: string | null;
}

export interface PlayerMilestone {
  id: number;
  player_id: number;
  format_id: number | null;
  milestone_type: string;
  record_value: string;
  achieved_on: string | null;
  data_status: string;
  source_name: string | null;
  source_url: string | null;
  details: Record<string, unknown> | null;
}

export interface Team {
  id: number;
  name: string;
  short_name: string | null;
  country_code: string | null;
  gender: Gender;
  team_type: string;
}

export interface TeamRoster {
  team: Team;
  members: Array<{
    player_id: number;
    full_name: string;
    start_date: string | null;
    end_date: string | null;
    source: string;
  }>;
}

export interface CricketMatch {
  id: number;
  competition_id: number | null;
  season_id: number | null;
  format_id: number | null;
  home_team_id: number | null;
  away_team_id: number | null;
  match_date: string | null;
  venue: string | null;
  status: string;
  gender: Gender;
  result: string | null;
  source_name: string | null;
  source_url: string | null;
  data_status: string | null;
}

export interface MatchDetail extends CricketMatch {
  winner_team_id: number | null;
  player_of_match_id: number | null;
  outcome_details: Record<string, unknown> | null;
}

export interface MatchScorecard {
  match_id: number;
  innings: Array<{
    id: number;
    innings_number: number;
    batting_team_id: number | null;
    total_runs: number;
    wickets: number;
    legal_balls: number;
  }>;
  batting: Array<{
    id: number;
    player_id: number;
    innings_number: number;
    runs: number;
    balls: number | null;
    fours: number | null;
    sixes: number | null;
    not_out: boolean;
    dismissal: string | null;
  }>;
  bowling: Array<{
    id: number;
    player_id: number;
    innings_number: number;
    overs: number | null;
    maidens: number | null;
    runs_conceded: number | null;
    wickets: number;
  }>;
  fielding: Array<{
    id: number;
    player_id: number;
    catches: number;
    stumpings: number;
    run_outs: number;
  }>;
  partnerships: Array<{
    id: number;
    innings_number: number;
    partnership_number: number;
    player_a_id: number | null;
    player_b_id: number | null;
    runs: number;
    balls: number | null;
    wickets: number;
  }>;
  deliveries: Array<{
    id: number;
    innings_number: number;
    over_number: number;
    delivery_number: number;
    batter_id: number | null;
    bowler_id: number | null;
    batter_runs: number;
    extras: number;
    total_runs: number;
    wicket_detail: Array<Record<string, unknown>> | null;
  }>;
}

export interface Competition {
  id: number;
  name: string;
  format_id: number | null;
  gender: Gender;
}

export interface Season {
  id: number;
  competition_id: number;
  name: string;
}

export interface CricketFormat {
  id: number;
  code: string;
  name: string;
}

export interface Country {
  id: number;
  name: string;
  iso_code: string;
}

export interface DataSource {
  name: string;
  status: string;
  access_mode: string;
  coverage: string;
  attribution: string | null;
  license_url: string | null;
  documentation_url: string | null;
  database_ingestion: boolean | null;
}

export interface LeaderboardEntry {
  player_id: number;
  metric: string;
  value?: number;
  wickets?: number;
  runs?: number;
  format_id: number | null;
  competition_id: number | null;
  data_status: string;
  source_name: string | null;
  source_url: string | null;
}

export interface ApiHealth {
  status: string;
  service: string;
}

export interface ApiReadiness {
  status: string;
  database: string;
  schema_revision: string;
}
