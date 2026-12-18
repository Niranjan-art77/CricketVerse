import type { ReactNode } from "react";
import { useMemo, useState } from "react";
import { ExternalLink, Trophy } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { formatNumber, humanize } from "../lib/format";

type RecordRow = Record<string, unknown>;

function RecordValue({ value }: { value: unknown }) {
  if (typeof value === "number") return <>{formatNumber(value)}</>;
  if (typeof value === "string") return <>{value}</>;
  return <>—</>;
}

function SourceCell({ row }: { row: RecordRow }) {
  const source = typeof row.source_name === "string" ? row.source_name : null;
  const url = typeof row.source_url === "string" ? row.source_url : null;
  return (
    <span className="inline-flex items-center gap-2 text-xs text-slate-500">
      {source || "Source not recorded"}
      {url && <a aria-label="Open record source" className="hover:text-lime-200" href={url} rel="noreferrer" target="_blank"><ExternalLink size={12} /></a>}
    </span>
  );
}

export function RecordsPage() {
  const [gender, setGender] = useState("");
  const [format, setFormat] = useState("");
  const formats = useApiQuery("records:formats", (signal) => cricketApi.formats(signal));
  const [competitionId, setCompetitionId] = useState("");
  const [seasonId, setSeasonId] = useState("");
  const competitions = useApiQuery("records:competitions", (signal) => cricketApi.competitions(signal));
  const seasons = useApiQuery("records:seasons", (signal) => cricketApi.seasons(signal));
  const query = useMemo(() => ({ gender, format, competitionId, seasonId }), [gender, format, competitionId, seasonId]);
  const key = JSON.stringify(query);
  const fastest = useApiQuery(`records:fastest:${key}`, (signal) => cricketApi.fastestCenturies({
    gender: query.gender || undefined,
    format: query.format || undefined,
    competition_id: query.competitionId ? Number(query.competitionId) : undefined,
    season_id: query.seasonId ? Number(query.seasonId) : undefined,
    limit: 20,
  }, signal));
  const partnerships = useApiQuery(`records:partnerships:${key}`, (signal) => cricketApi.partnerships({
    gender: query.gender || undefined,
    format: query.format || undefined,
    competition_id: query.competitionId ? Number(query.competitionId) : undefined,
    season_id: query.seasonId ? Number(query.seasonId) : undefined,
    limit: 20,
  }, signal));
  const teamInnings = useApiQuery(`records:team-innings:${key}`, (signal) => cricketApi.teamInnings({
    gender: query.gender || undefined,
    format: query.format || undefined,
    competition_id: query.competitionId ? Number(query.competitionId) : undefined,
    season_id: query.seasonId ? Number(query.seasonId) : undefined,
    metric: "highest_total",
    limit: 20,
  }, signal));
  const recordTables: Array<{
    title: string;
    description: string;
    state: typeof fastest;
    columns: Array<[string, (row: RecordRow) => ReactNode]>;
    rowId: (row: RecordRow) => string;
  }> = [
    {
      title: "Fastest centuries",
      description: "Verified innings scorecards with at least 100 runs",
      state: fastest,
      columns: [
        ["Player", (row) => typeof row.player_id === "number" ? <Link className="text-slate-200 hover:text-lime-200" to={`/players/${row.player_id}`}>{String(row.player_name || `Player #${row.player_id}`)}</Link> : "—"],
        ["Runs", (row) => <RecordValue value={row.runs} />],
        ["Balls", (row) => <RecordValue value={row.balls} />],
        ["Data status", (row) => <span className="badge badge-verified">{humanize(String(row.data_status || ""))}</span>],
        ["Source", (row) => <SourceCell row={row} />],
      ],
      rowId: (row) => `${row.player_id}-${row.match_id}`,
    },
    {
      title: "Best partnerships",
      description: "Stored verified partnership records",
      state: partnerships,
      columns: [
        ["Players", (row) => (
          <span className="inline-flex gap-1">
            {typeof row.player_a_id === "number" ? <Link className="text-slate-200 hover:text-lime-200" to={`/players/${row.player_a_id}`}>#{row.player_a_id}</Link> : "—"}
            <span className="text-slate-600">/</span>
            {typeof row.player_b_id === "number" ? <Link className="text-slate-200 hover:text-lime-200" to={`/players/${row.player_b_id}`}>#{row.player_b_id}</Link> : "—"}
          </span>
        )],
        ["Runs", (row) => <RecordValue value={row.runs} />],
        ["Balls", (row) => <RecordValue value={row.balls} />],
        ["Match", (row) => typeof row.match_id === "number" ? <Link className="text-lime-200" to={`/matches/${row.match_id}`}>Match #{row.match_id}</Link> : "—"],
        ["Source", (row) => <SourceCell row={row} />],
      ],
      rowId: (row) => `${row.match_id}-${row.innings_number}-${row.partnership_number}`,
    },
    {
      title: "Highest team innings",
      description: "Verified innings totals in stored scorecards",
      state: teamInnings,
      columns: [
        ["Team", (row) => typeof row.team_id === "number" ? <Link className="text-slate-200 hover:text-lime-200" to={`/teams/${row.team_id}`}>{String(row.team_name || `Team #${row.team_id}`)}</Link> : "—"],
        ["Runs", (row) => <RecordValue value={row.runs} />],
        ["Wickets", (row) => <RecordValue value={row.wickets} />],
        ["Match", (row) => typeof row.match_id === "number" ? <Link className="text-lime-200" to={`/matches/${row.match_id}`}>Match #{row.match_id}</Link> : "—"],
        ["Source", (row) => <SourceCell row={row} />],
      ],
      rowId: (row) => `${row.match_id}-${row.innings_number}`,
    },
  ];

  return (
    <>
      <PageHeading eyebrow="Historical records" title="Records from stored data" description="These record lists are backed by validated scorecards and statistics. No unverified record is generated here." />
      <Surface className="mb-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4">
        <select aria-label="Filter records by gender" className="select" onChange={(event) => setGender(event.target.value)} value={gender}>
          <option value="">All genders</option><option value="men">Men</option><option value="women">Women</option>
        </select>
        <select aria-label="Filter records by format" className="select" onChange={(event) => setFormat(event.target.value)} value={format}>
          <option value="">All formats</option>{formats.data?.map((item) => <option key={item.id} value={item.code}>{item.name}</option>)}
        </select>
        <select aria-label="Filter records by competition" className="select" onChange={(event) => { setCompetitionId(event.target.value); setSeasonId(""); }} value={competitionId}>
          <option value="">All competitions</option>{competitions.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <select aria-label="Filter records by season" className="select" onChange={(event) => setSeasonId(event.target.value)} value={seasonId}>
          <option value="">All seasons</option>{seasons.data?.filter((item) => !competitionId || item.competition_id === Number(competitionId)).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </Surface>
      <div className="space-y-5">
        {recordTables.map(({ title, description, state, columns, rowId }) => (
          <Surface className="overflow-hidden" key={title}>
            <div className="flex items-center gap-3 border-b border-slate-800 px-5 py-4">
              <span className="grid h-9 w-9 place-items-center rounded-lg bg-lime-300/10 text-lime-200"><Trophy size={17} /></span>
              <div><h2 className="text-sm font-semibold text-white">{title}</h2><p className="mt-1 text-xs text-slate-500">{description}</p></div>
            </div>
            {state.loading && <LoadingState />}
            {state.error && <ErrorState message={state.error} onRetry={state.refresh} />}
            {state.data?.length === 0 && <EmptyState title="No matching records stored" />}
            {state.data && state.data.length > 0 && (
              <div className="table-wrap">
                <table className="data-table min-w-[720px]">
                  <thead><tr>{columns.map(([label]) => <th key={label}>{label}</th>)}</tr></thead>
                  <tbody>{state.data.map((value, index) => {
                    const row = value as RecordRow;
                    return <tr key={rowId(row) || index}>{columns.map(([label, render]) => <td key={label}>{render(row)}</td>)}</tr>;
                  })}</tbody>
                </table>
              </div>
            )}
          </Surface>
        ))}
      </div>
      <p className="mt-4 text-xs text-slate-600">The frontend shows only fields returned by the records APIs, preserving provenance and source links where provided.</p>
    </>
  );
}
