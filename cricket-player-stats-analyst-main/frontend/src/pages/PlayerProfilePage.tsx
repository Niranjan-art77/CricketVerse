import { useMemo } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowLeft, Award, ExternalLink, UserRound } from "lucide-react";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { formatDate, formatNumber, humanize, sourceLabel } from "../lib/format";
import type { PlayerStatistics } from "../types/api";

function ScopeStats({
  rows,
  formatNames,
  competitionNames,
  seasonNames,
}: {
  rows: PlayerStatistics[];
  formatNames: Map<number, string>;
  competitionNames: Map<number, string>;
  seasonNames: Map<number, string>;
}) {
  if (!rows.length) return <EmptyState title="No statistics recorded" description="Statistics will appear when validated match data is imported." />;
  return (
    <div className="table-wrap">
      <table className="data-table min-w-[900px]">
        <thead><tr><th>Scope</th><th>Format</th><th>Competition / season</th><th>Matches</th><th>Runs</th><th>Avg</th><th>SR</th><th>100s / 50s</th><th>Wickets</th><th>Bowling avg</th><th>Economy</th><th>Data status</th></tr></thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td>{humanize(row.scope)}</td>
              <td>{row.format_id ? formatNames.get(row.format_id) || `Format #${row.format_id}` : "All formats"}</td>
              <td>{[
                row.competition_id ? competitionNames.get(row.competition_id) || `Competition #${row.competition_id}` : null,
                row.season_id ? seasonNames.get(row.season_id) || `Season #${row.season_id}` : null,
              ].filter(Boolean).join(" · ") || "—"}</td>
              <td>{formatNumber(row.batting_matches ?? row.bowling_matches)}</td>
              <td>{formatNumber(row.runs)}</td>
              <td>{formatNumber(row.batting_average, 2)}</td>
              <td>{formatNumber(row.batting_strike_rate, 2)}</td>
              <td>{formatNumber(row.centuries)} / {formatNumber(row.half_centuries)}</td>
              <td>{formatNumber(row.wickets)}</td>
              <td>{formatNumber(row.bowling_average, 2)}</td>
              <td>{formatNumber(row.economy, 2)}</td>
              <td><span className={`badge ${row.data_status === "verified" ? "badge-verified" : ""}`}>{humanize(row.data_status)}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PlayerProfilePage() {
  const { playerId } = useParams();
  const id = Number(playerId);
  const validId = Number.isSafeInteger(id) && id > 0;
  const player = useApiQuery(`player:${playerId}`, (signal) => validId ? cricketApi.player(id, signal) : Promise.reject(new Error("Invalid player ID.")));
  const statistics = useApiQuery(`player:${playerId}:stats`, (signal) => validId ? cricketApi.playerStatistics(id, signal) : Promise.resolve([]));
  const records = useApiQuery(`player:${playerId}:records`, (signal) => validId ? cricketApi.playerRecords(id, signal) : Promise.resolve([]));
  const matches = useApiQuery(`player:${playerId}:matches`, (signal) => validId ? cricketApi.playerMatches(id, signal) : Promise.resolve([]));
  const formats = useApiQuery("profile:formats", (signal) => cricketApi.formats(signal));
  const competitions = useApiQuery("profile:competitions", (signal) => cricketApi.competitions(signal));
  const seasons = useApiQuery("profile:seasons", (signal) => cricketApi.seasons(signal));
  const formatNames = useMemo(() => new Map((formats.data ?? []).map((format) => [format.id, format.name])), [formats.data]);
  const competitionNames = useMemo(() => new Map((competitions.data ?? []).map((competition) => [competition.id, competition.name])), [competitions.data]);
  const seasonNames = useMemo(() => new Map((seasons.data ?? []).map((season) => [season.id, season.name])), [seasons.data]);
  const profile = player.data?.profile;
  const chartRows = (statistics.data ?? []).filter((row) => row.scope === "format" && row.format_id);
  const battingData = chartRows.filter((row) => row.runs !== null).map((row) => ({
    format: formatNames.get(row.format_id!) || `Format #${row.format_id}`,
    runs: row.runs,
    average: row.batting_average,
  }));
  const bowlingData = chartRows.filter((row) => row.wickets !== null).map((row) => ({
    format: formatNames.get(row.format_id!) || `Format #${row.format_id}`,
    wickets: row.wickets,
    economy: row.economy,
  }));

  if (player.loading) return <LoadingState label="Loading player profile..." />;
  if (player.error) return <ErrorState message={player.error} onRetry={player.refresh} />;
  if (!player.data) return <EmptyState title="Player profile unavailable" />;

  return (
    <>
      <Link className="mb-5 inline-flex items-center gap-2 text-sm text-slate-400 hover:text-lime-200" to="/players"><ArrowLeft size={15} /> Back to players</Link>
      <Surface className="mb-5 overflow-hidden">
        <div className="flex flex-col gap-5 p-5 sm:flex-row sm:items-center sm:p-7">
          {profile?.profile_image_url ? (
            <img alt={`${player.data.full_name} profile`} className="h-24 w-24 rounded-2xl object-cover" src={profile.profile_image_url} />
          ) : (
            <span className="grid h-24 w-24 place-items-center rounded-2xl border border-slate-700 bg-slate-900 text-lime-200"><UserRound size={36} /></span>
          )}
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-lime-300">Player profile · #{player.data.id}</p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-white sm:text-4xl">{player.data.full_name}</h1>
            <div className="mt-3 flex flex-wrap gap-2">
              <span className="badge">{humanize(player.data.gender)}</span>
              {player.data.country_code && <span className="badge">{player.data.country_code}</span>}
              {profile && <span className="badge">{humanize(profile.playing_role)}</span>}
              {profile && <span className="badge">{humanize(profile.status)}</span>}
            </div>
          </div>
        </div>
        {profile && (
          <div className="grid gap-px border-t border-slate-800 bg-slate-800/70 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Batting style", profile.batting_style],
              ["Bowling style", profile.bowling_style],
              ["Date of birth", profile.date_of_birth ? formatDate(profile.date_of_birth) : null],
              ["Birth place", profile.birth_place],
            ].filter(([, value]) => value).map(([label, value]) => (
              <div className="bg-[#0d1521] px-5 py-4" key={label}>
                <p className="text-[10px] uppercase tracking-wide text-slate-500">{label}</p>
                <p className="mt-1 text-sm text-slate-200">{value}</p>
              </div>
            ))}
          </div>
        )}
        {profile?.biography && <p className="border-t border-slate-800 px-5 py-4 text-sm leading-6 text-slate-300">{profile.biography}</p>}
      </Surface>

      <PageHeading eyebrow="Performance" title="Career statistics" description="Format-specific and career summaries returned by the connected database, including their provenance status." />
      {statistics.loading && <Surface className="p-3"><LoadingState /></Surface>}
      {statistics.error && <Surface className="p-3"><ErrorState message={statistics.error} onRetry={statistics.refresh} /></Surface>}
      {statistics.data && (
        <Surface className="overflow-hidden">
          <ScopeStats
            rows={statistics.data}
            formatNames={formatNames}
            competitionNames={competitionNames}
            seasonNames={seasonNames}
          />
        </Surface>
      )}

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <Surface className="p-5">
          <p className="text-sm font-semibold text-white">Batting by format</p>
          <p className="mt-1 text-xs text-slate-500">Runs and averages from stored format summaries</p>
          {battingData.length ? (
            <div className="mt-5 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={battingData} margin={{ left: 0, right: 12, top: 8, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="format" axisLine={false} tickLine={false} />
                  <YAxis axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: "#0c1421", border: "1px solid #334155", borderRadius: 10 }} />
                  <Bar dataKey="runs" fill="#c4f06a" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No format-wise batting data" />}
        </Surface>
        <Surface className="p-5">
          <p className="text-sm font-semibold text-white">Bowling by format</p>
          <p className="mt-1 text-xs text-slate-500">Wickets from stored format summaries</p>
          {bowlingData.length ? (
            <div className="mt-5 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bowlingData} margin={{ left: 0, right: 12, top: 8, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="format" axisLine={false} tickLine={false} />
                  <YAxis axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: "#0c1421", border: "1px solid #334155", borderRadius: 10 }} />
                  <Bar dataKey="wickets" fill="#65c7b5" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No format-wise bowling data" />}
        </Surface>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <Surface className="p-5">
          <div className="mb-4 flex items-center gap-2"><Award className="text-lime-300" size={17} /><h2 className="text-sm font-semibold text-white">Records and achievements</h2></div>
          {records.loading && <LoadingState />}
          {records.error && <ErrorState message={records.error} onRetry={records.refresh} />}
          {records.data?.length === 0 && <EmptyState title="No records recorded" />}
          {records.data?.map((record) => (
            <div className="border-t border-slate-800 py-3 first:border-0" key={record.id}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-slate-200">{humanize(record.milestone_type)} · {record.record_value}</p>
                <span className={`badge ${record.data_status === "verified" ? "badge-verified" : ""}`}>{humanize(record.data_status)}</span>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                {record.achieved_on && <span>{formatDate(record.achieved_on)}</span>}
                {record.source_name && <span>{sourceLabel(record.source_name)}</span>}
                {record.source_url && <a className="inline-flex items-center gap-1 hover:text-lime-200" href={record.source_url} rel="noreferrer" target="_blank">Source <ExternalLink size={11} /></a>}
              </div>
            </div>
          ))}
        </Surface>
        <Surface className="p-5">
          <h2 className="mb-4 text-sm font-semibold text-white">Match history</h2>
          {matches.loading && <LoadingState />}
          {matches.error && <ErrorState message={matches.error} onRetry={matches.refresh} />}
          {matches.data?.length === 0 && <EmptyState title="No match appearances recorded" />}
          {matches.data?.map((match) => (
            <Link className="flex items-center justify-between gap-3 border-t border-slate-800 py-3 first:border-0" key={match.id} to={`/matches/${match.id}`}>
              <span>
                <span className="block text-sm text-slate-200">{match.result || `Match #${match.id}`}</span>
                <span className="mt-1 block text-xs text-slate-500">{formatDate(match.match_date)} · {match.source_name || "Source not recorded"}</span>
              </span>
              <span className="badge">{humanize(match.status)}</span>
            </Link>
          ))}
        </Surface>
      </div>
    </>
  );
}
