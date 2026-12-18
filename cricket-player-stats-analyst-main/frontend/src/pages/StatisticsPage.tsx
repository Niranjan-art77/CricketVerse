import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Link, useLocation } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { formatNumber, humanize } from "../lib/format";
import type { LeaderboardEntry } from "../types/api";

const metrics = [
  ["highest_run_scorers", "Most runs"],
  ["highest_wicket_takers", "Most wickets"],
  ["most_centuries", "Most centuries"],
  ["best_batting_averages", "Best batting averages"],
  ["highest_strike_rates", "Highest strike rates"],
  ["best_bowling_averages", "Best bowling averages"],
  ["most_five_wicket_hauls", "Five-wicket hauls"],
  ["highest_individual_scores", "Highest individual scores"],
  ["best_bowling_figures", "Best bowling figures"],
] as const;

function metricValue(entry: LeaderboardEntry, metric: string): number {
  if (metric === "best_bowling_figures") return entry.wickets ?? 0;
  return entry.value ?? 0;
}

function displayMetric(entry: LeaderboardEntry, metric: string): string {
  if (metric === "best_bowling_figures") return `${entry.wickets ?? "—"}/${entry.runs ?? "—"}`;
  return formatNumber(entry.value, metric.includes("average") || metric.includes("rate") ? 2 : 0);
}

export function StatisticsPage() {
  const { pathname } = useLocation();
  const leaderboardView = pathname === "/leaderboards";
  const [metric, setMetric] = useState<string>("highest_run_scorers");
  const [gender, setGender] = useState("");
  const [format, setFormat] = useState("");
  const [competitionId, setCompetitionId] = useState("");
  const [seasonId, setSeasonId] = useState("");
  const [minimumMatches, setMinimumMatches] = useState(0);
  const formats = useApiQuery("statistics:formats", (signal) => cricketApi.formats(signal));
  const competitions = useApiQuery("statistics:competitions", (signal) => cricketApi.competitions(signal));
  const seasons = useApiQuery("statistics:seasons", (signal) => cricketApi.seasons(signal));
  const query = useMemo(() => ({ metric, gender, format, competitionId, seasonId, minimumMatches }), [metric, gender, format, competitionId, seasonId, minimumMatches]);
  const result = useApiQuery(`leaderboard:${JSON.stringify(query)}`, (signal) =>
    cricketApi.leaderboard({
      metric: query.metric,
      gender: query.gender || undefined,
      format: query.format || undefined,
      competition_id: query.competitionId ? Number(query.competitionId) : undefined,
      season_id: query.seasonId ? Number(query.seasonId) : undefined,
      minimum_matches: query.minimumMatches,
      limit: 25,
    }, signal),
  );
  const label = metrics.find(([key]) => key === metric)?.[1] || humanize(metric);
  const chartLabel = metric === "best_bowling_figures" ? "Wickets in best figures" : label;
  const chartData = (result.data ?? []).map((entry) => ({
    player: `#${entry.player_id}`,
    playerId: entry.player_id,
    value: metricValue(entry, metric),
  }));

  return (
    <>
      <PageHeading
        eyebrow={leaderboardView ? "Leaderboards" : "Statistics"}
        title={leaderboardView ? "Verified leaderboards" : "Statistics explorer"}
        description="Every ranking below is returned by the backend from stored statistics marked verified."
      />
      <Surface className="mb-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
        <select aria-label="Leaderboard metric" className="select" onChange={(event) => setMetric(event.target.value)} value={metric}>
          {metrics.map(([key, title]) => <option key={key} value={key}>{title}</option>)}
        </select>
        <select aria-label="Filter leaderboard by gender" className="select" onChange={(event) => setGender(event.target.value)} value={gender}>
          <option value="">All genders</option><option value="men">Men</option><option value="women">Women</option>
        </select>
        <select aria-label="Filter leaderboard by format" className="select" onChange={(event) => setFormat(event.target.value)} value={format}>
          <option value="">All formats</option>{formats.data?.map((item) => <option key={item.id} value={item.code}>{item.name}</option>)}
        </select>
        <select aria-label="Filter leaderboard by competition" className="select" onChange={(event) => { setCompetitionId(event.target.value); setSeasonId(""); }} value={competitionId}>
          <option value="">All competitions</option>{competitions.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <select aria-label="Filter leaderboard by season" className="select" onChange={(event) => setSeasonId(event.target.value)} value={seasonId}>
          <option value="">All seasons</option>{seasons.data?.filter((item) => !competitionId || item.competition_id === Number(competitionId)).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <label className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/25 px-3 text-xs text-slate-400">
          Minimum matches
          <input aria-label="Minimum matches" className="input ml-auto w-20" min={0} onChange={(event) => setMinimumMatches(Number(event.target.value))} type="number" value={minimumMatches} />
        </label>
      </Surface>

      <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        <Surface className="p-5">
          <p className="text-sm font-semibold text-white">{label}</p>
          <p className="mt-1 text-xs text-slate-500">The chart uses API-returned player IDs. Select an ID to open that player&apos;s profile.</p>
          {result.loading && <LoadingState label="Loading verified statistics..." />}
          {result.error && <ErrorState message={result.error} onRetry={result.refresh} />}
          {result.data?.length === 0 && <EmptyState title="No verified statistics for this selection" description="Try another format or reduce the minimum matches." />}
          {chartData.length > 0 && (
            <div className="mt-5 h-[390px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} layout="vertical" margin={{ left: 8, right: 22, top: 5, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" axisLine={false} tickLine={false} />
                  <YAxis dataKey="player" type="category" width={52} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: "#0c1421", border: "1px solid #334155", borderRadius: 10 }} />
                  <Bar dataKey="value" name={chartLabel} fill="#c4f06a" radius={[0, 5, 5, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Surface>
        <Surface className="overflow-hidden">
          <div className="border-b border-slate-800 px-5 py-4">
            <p className="text-sm font-semibold text-white">Ranked results</p>
            <p className="mt-1 text-xs text-slate-500">Maximum 25 rows · totals are not provided by the API</p>
          </div>
          {result.loading && <LoadingState />}
          {result.error && <ErrorState message={result.error} onRetry={result.refresh} />}
          {result.data?.length === 0 && <EmptyState title="No results available" />}
          {result.data && result.data.length > 0 && (
            <div className="table-wrap">
              <table className="data-table min-w-[380px]">
                <thead><tr><th>Rank</th><th>Player</th><th>{label}</th><th>Provenance</th></tr></thead>
                <tbody>{result.data.map((entry, index) => (
                  <tr key={`${entry.player_id}-${index}`}>
                    <td className="text-slate-500">{index + 1}</td>
                    <td><Link className="text-slate-200 hover:text-lime-200" to={`/players/${entry.player_id}`}>Player #{entry.player_id}</Link></td>
                    <td className="font-semibold text-slate-100">{displayMetric(entry, metric)}</td>
                    <td><span className="badge badge-verified">{humanize(entry.data_status)}</span></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </Surface>
      </div>
      <p className="mt-4 text-xs text-slate-600">Records are not calculated or filled in by the frontend. Missing entries mean the backend has no matching verified statistic.</p>
    </>
  );
}
