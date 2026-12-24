import axios from "axios";
import type {
  ApiHealth,
  ApiReadiness,
  Competition,
  Country,
  CricketFormat,
  CricketMatch,
  DataSource,
  LeaderboardEntry,
  MatchDetail,
  MatchScorecard,
  Player,
  PlayerMilestone,
  PlayerStatistics,
  Season,
  Team,
  TeamRoster,
} from "../types/api";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 15_000,
  headers: { Accept: "application/json" },
});

export const cricketApi = {
  health: (signal?: AbortSignal) =>
    api.get<ApiHealth>("/health", { signal }).then(({ data }) => data),
  readiness: (signal?: AbortSignal) =>
    api.get<ApiReadiness>("/health/ready", { signal }).then(({ data }) => data),
  players: (
    params: Record<string, string | number | undefined>,
    signal?: AbortSignal,
  ) => api.get<Player[]>("/players", { params, signal }).then(({ data }) => data),
  searchPlayers: (
    q: string,
    params?: Record<string, string | number | undefined>,
    signal?: AbortSignal,
  ) => api.get<Player[]>("/players/search", { params: { q, limit: 12, ...params }, signal }).then(({ data }) => data),
  player: (id: number, signal?: AbortSignal) =>
    api.get<Player>(`/players/${id}`, { signal }).then(({ data }) => data),
  playerStatistics: (id: number, signal?: AbortSignal) =>
    api.get<PlayerStatistics[]>(`/players/${id}/statistics`, { signal }).then(({ data }) => data),
  playerCareer: (id: number, signal?: AbortSignal) =>
    api.get<PlayerStatistics[]>(`/players/${id}/career`, { signal }).then(({ data }) => data),
  playerRecords: (id: number, signal?: AbortSignal) =>
    api.get<PlayerMilestone[]>(`/players/${id}/records`, { signal }).then(({ data }) => data),
  playerMatches: (id: number, signal?: AbortSignal) =>
    api.get<MatchDetail[]>(`/players/${id}/matches`, { params: { limit: 20 }, signal }).then(({ data }) => data),
  teams: (params: Record<string, string | number | undefined>, signal?: AbortSignal) =>
    api.get<Team[]>("/teams", { params, signal }).then(({ data }) => data),
  team: (id: number, signal?: AbortSignal) =>
    api.get<Team>(`/teams/${id}`, { signal }).then(({ data }) => data),
  teamRoster: (id: number, signal?: AbortSignal) =>
    api.get<TeamRoster>(`/teams/${id}/roster`, { signal }).then(({ data }) => data),
  matches: (
    params: Record<string, string | number | undefined>,
    signal?: AbortSignal,
  ) => api.get<CricketMatch[]>("/matches", { params, signal }).then(({ data }) => data),
  match: (id: number, signal?: AbortSignal) =>
    api.get<MatchDetail>(`/matches/${id}`, { signal }).then(({ data }) => data),
  scorecard: (id: number, signal?: AbortSignal) =>
    api.get<MatchScorecard>(`/matches/${id}/scorecard`, { signal }).then(({ data }) => data),
  formats: (signal?: AbortSignal) =>
    api.get<CricketFormat[]>("/cricket/formats", { params: { limit: 500 }, signal }).then(({ data }) => data),
  competitions: (signal?: AbortSignal) =>
    api.get<Competition[]>("/competitions", { params: { limit: 500 }, signal }).then(({ data }) => data),
  seasons: (signal?: AbortSignal) =>
    api.get<Season[]>("/seasons", { params: { limit: 500 }, signal }).then(({ data }) => data),
  countries: (signal?: AbortSignal) =>
    api.get<Country[]>("/countries", { params: { limit: 500 }, signal }).then(({ data }) => data),
  dataSources: (signal?: AbortSignal) =>
    api.get<DataSource[]>("/data-sources", { signal }).then(({ data }) => data),
  leaderboard: (
    params: Record<string, string | number | undefined>,
    signal?: AbortSignal,
  ) => api.get<LeaderboardEntry[]>("/records/leaderboards", { params, signal }).then(({ data }) => data),
  fastestCenturies: (params: Record<string, string | number | undefined>, signal?: AbortSignal) =>
    api.get<Record<string, unknown>[]>("/records/fastest-centuries", { params, signal }).then(({ data }) => data),
  partnerships: (params: Record<string, string | number | undefined>, signal?: AbortSignal) =>
    api.get<Record<string, unknown>[]>("/records/partnerships", { params, signal }).then(({ data }) => data),
  teamInnings: (params: Record<string, string | number | undefined>, signal?: AbortSignal) =>
    api.get<Record<string, unknown>[]>("/records/team-innings", { params, signal }).then(({ data }) => data),
};

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (error.response?.status === 404) return "This item was not found.";
    if (error.response?.status === 503) {
      return "The CricketVerse database is unavailable or its migrations are not current.";
    }
    if (error.response) return `The API returned an error (${error.response.status}).`;
    if (error.code === "ECONNABORTED") return "The API request timed out. Please try again.";
    return "Could not reach the CricketVerse API. Check that the backend is running.";
  }
  return "Something went wrong while loading this information.";
}
