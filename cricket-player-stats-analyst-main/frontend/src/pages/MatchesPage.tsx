import { useMemo, useState } from "react";
import { ArrowLeft, ChevronRight } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { formatDate, formatNumber, humanize } from "../lib/format";
import type { CricketMatch, Player } from "../types/api";

function MatchDirectory() {
  const [gender, setGender] = useState("");
  const [format, setFormat] = useState("");
  const [competitionId, setCompetitionId] = useState("");
  const [seasonId, setSeasonId] = useState("");
  const [teamId, setTeamId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const formats = useApiQuery("matches:formats", (signal) => cricketApi.formats(signal));
  const competitions = useApiQuery("matches:competitions", (signal) => cricketApi.competitions(signal));
  const seasons = useApiQuery("matches:seasons", (signal) => cricketApi.seasons(signal));
  const query = useMemo(() => ({ gender, format, competitionId, seasonId, teamId, dateFrom, dateTo }), [gender, format, competitionId, seasonId, teamId, dateFrom, dateTo]);
  const result = useApiQuery(`matches:${JSON.stringify(query)}`, (signal) =>
    cricketApi.matches({
      gender: query.gender || undefined,
      format: query.format || undefined,
      competition_id: query.competitionId ? Number(query.competitionId) : undefined,
      season_id: query.seasonId ? Number(query.seasonId) : undefined,
      team_id: query.teamId ? Number(query.teamId) : undefined,
      date_from: query.dateFrom ? `${query.dateFrom}T00:00:00` : undefined,
      date_to: query.dateTo ? `${query.dateTo}T23:59:59` : undefined,
      sort_by: "match_date",
      sort_order: "desc",
      limit: 50,
      offset: 0,
    }, signal),
  );
  const formatNames = new Map((formats.data ?? []).map((item) => [item.id, item.name]));
  const competitionNames = new Map((competitions.data ?? []).map((item) => [item.id, item.name]));

  return (
    <>
      <PageHeading eyebrow="Match center" title="Match archive" description="Search stored match records. This archive does not provide live scores." />
      <Surface className="mb-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
        <select aria-label="Filter matches by gender" className="select" onChange={(event) => setGender(event.target.value)} value={gender}>
          <option value="">All genders</option><option value="men">Men</option><option value="women">Women</option>
        </select>
        <select aria-label="Filter matches by format" className="select" onChange={(event) => setFormat(event.target.value)} value={format}>
          <option value="">All formats</option>{formats.data?.map((item) => <option key={item.id} value={item.code}>{item.name}</option>)}
        </select>
        <select aria-label="Filter matches by competition" className="select" onChange={(event) => setCompetitionId(event.target.value)} value={competitionId}>
          <option value="">All competitions</option>{competitions.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <select aria-label="Filter matches by season" className="select" onChange={(event) => setSeasonId(event.target.value)} value={seasonId}>
          <option value="">All seasons</option>{seasons.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <input aria-label="Filter matches by team ID" className="input" min={1} onChange={(event) => setTeamId(event.target.value)} placeholder="Team ID" type="number" value={teamId} />
        <input aria-label="Date from" className="input" onChange={(event) => setDateFrom(event.target.value)} type="date" value={dateFrom} />
        <input aria-label="Date to" className="input" onChange={(event) => setDateTo(event.target.value)} type="date" value={dateTo} />
      </Surface>
      <Surface className="overflow-hidden">
        <div className="border-b border-slate-800 px-5 py-4">
          <p className="text-sm font-semibold text-white">Stored match records</p>
          <p className="mt-1 text-xs text-slate-500">{result.data ? `${result.data.length} matches returned` : "Sorted by match date, newest first"}</p>
        </div>
        {result.loading && <LoadingState label="Loading match records..." />}
        {result.error && <ErrorState message={result.error} onRetry={result.refresh} />}
        {result.data?.length === 0 && <EmptyState title="No matches match these filters" description="Try widening the date range or removing a filter." />}
        {result.data && result.data.length > 0 && (
          <div className="table-wrap">
            <table className="data-table min-w-[780px]">
              <thead><tr><th>Match</th><th>Date</th><th>Competition</th><th>Format</th><th>Status</th><th>Data source</th><th></th></tr></thead>
              <tbody>{result.data.map((match) => <MatchRow competitionNames={competitionNames} formatNames={formatNames} key={match.id} match={match} />)}</tbody>
            </table>
          </div>
        )}
      </Surface>
    </>
  );
}

function MatchRow({
  match,
  formatNames,
  competitionNames,
}: {
  match: CricketMatch;
  formatNames: Map<number, string>;
  competitionNames: Map<number, string>;
}) {
  return (
    <tr>
      <td className="min-w-[220px]">
        <span className="block font-medium text-slate-200">
          {match.home_team_id ? `Team #${match.home_team_id}` : "Team not recorded"}
          <span className="mx-1.5 text-slate-600">vs</span>
          {match.away_team_id ? `Team #${match.away_team_id}` : "Team not recorded"}
        </span>
        <span className="mt-1 block text-xs text-slate-500">{match.venue || "Venue not recorded"}</span>
      </td>
      <td>{formatDate(match.match_date)}</td>
      <td>{match.competition_id ? competitionNames.get(match.competition_id) || `Competition #${match.competition_id}` : "—"}</td>
      <td>{match.format_id ? formatNames.get(match.format_id) || `Format #${match.format_id}` : "—"}</td>
      <td><span className="badge">{humanize(match.status)}</span></td>
      <td>{match.source_name || "Not recorded"}</td>
      <td><Link aria-label={`Open match ${match.id}`} className="text-slate-500 hover:text-lime-200" to={`/matches/${match.id}`}><ChevronRight size={17} /></Link></td>
    </tr>
  );
}

function MatchDetail({ id }: { id: number }) {
  const match = useApiQuery(`match:${id}`, (signal) => cricketApi.match(id, signal));
  const scorecard = useApiQuery(`match:${id}:scorecard`, (signal) => cricketApi.scorecard(id, signal));
  const playerIds = [...new Set([
    ...(scorecard.data?.batting ?? []).map((entry) => entry.player_id),
    ...(scorecard.data?.bowling ?? []).map((entry) => entry.player_id),
    ...(scorecard.data?.fielding ?? []).map((entry) => entry.player_id),
    ...(scorecard.data?.partnerships ?? []).flatMap((entry) => [entry.player_a_id, entry.player_b_id]).filter((value): value is number => value !== null),
  ])];
  const playerQuery = useApiQuery(`match:${id}:players:${playerIds.join(",")}`, async (signal) => {
    const players = await Promise.all(playerIds.map((playerId) => cricketApi.player(playerId, signal)));
    return new Map(players.map((player: Player) => [player.id, player.full_name]));
  });
  const teams = useApiQuery(`match:${id}:teams:${match.data?.home_team_id ?? ""}:${match.data?.away_team_id ?? ""}`, async (signal) => {
    if (!match.data) return new Map<number, string>();
    const ids = [...new Set([match.data.home_team_id, match.data.away_team_id].filter((value): value is number => value !== null))];
    const rows = await Promise.all(ids.map((teamId) => cricketApi.team(teamId, signal)));
    return new Map(rows.map((team) => [team.id, team.name]));
  });
  const playerName = (playerId: number | null) => playerId ? playerQuery.data?.get(playerId) || `Player #${playerId}` : "—";
  const teamName = (teamId: number | null) => teamId ? teams.data?.get(teamId) || `Team #${teamId}` : "Team not recorded";

  if (match.loading) return <LoadingState label="Loading match details..." />;
  if (match.error) return <ErrorState message={match.error} onRetry={match.refresh} />;
  if (!match.data) return <EmptyState title="Match record unavailable" />;

  return (
    <>
      <Link className="mb-5 inline-flex items-center gap-2 text-sm text-slate-400 hover:text-lime-200" to="/matches"><ArrowLeft size={15} /> Back to matches</Link>
      <PageHeading
        eyebrow={`${humanize(match.data.gender)} cricket · match #${match.data.id}`}
        title={`${teamName(match.data.home_team_id)} vs ${teamName(match.data.away_team_id)}`}
        description={`${formatDate(match.data.match_date)} · ${match.data.venue || "Venue not recorded"} · ${humanize(match.data.status)}`}
      />
      {match.data.result && <Surface className="mb-5 p-4"><p className="text-sm text-slate-200">{match.data.result}</p></Surface>}
      {scorecard.loading && <Surface className="p-4"><LoadingState label="Loading stored scorecard..." /></Surface>}
      {scorecard.error && <Surface className="p-4"><ErrorState message={scorecard.error} onRetry={scorecard.refresh} /></Surface>}
      {scorecard.data && (
        <div className="space-y-5">
          {scorecard.data.innings.length === 0 && <Surface className="p-4"><EmptyState title="No scorecard data for this match" /></Surface>}
          {scorecard.data.innings.map((innings) => {
            const batting = scorecard.data?.batting.filter((entry) => entry.innings_number === innings.innings_number) ?? [];
            const bowling = scorecard.data?.bowling.filter((entry) => entry.innings_number === innings.innings_number) ?? [];
            return (
              <Surface className="overflow-hidden" key={innings.id}>
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-4">
                  <div>
                    <p className="text-sm font-semibold text-white">Innings {innings.innings_number} · {teamName(innings.batting_team_id)}</p>
                    <p className="mt-1 text-xs text-slate-500">{innings.legal_balls} legal balls</p>
                  </div>
                  <p className="text-lg font-semibold text-lime-200">{formatNumber(innings.total_runs)}/{formatNumber(innings.wickets)}</p>
                </div>
                <div className="grid gap-0 xl:grid-cols-2">
                  <div className="table-wrap">
                    <table className="data-table min-w-[500px]">
                      <thead><tr><th>Batter</th><th>Dismissal</th><th>R</th><th>B</th><th>4s</th><th>6s</th></tr></thead>
                      <tbody>{batting.map((entry) => <tr key={entry.id}>
                        <td><Link className="text-slate-200 hover:text-lime-200" to={`/players/${entry.player_id}`}>{playerName(entry.player_id)}</Link></td>
                        <td>{entry.not_out ? "not out" : entry.dismissal || "—"}</td><td>{entry.runs}</td><td>{formatNumber(entry.balls)}</td><td>{formatNumber(entry.fours)}</td><td>{formatNumber(entry.sixes)}</td>
                      </tr>)}</tbody>
                    </table>
                    {batting.length === 0 && <p className="px-4 py-4 text-xs text-slate-500">No batting scorecard supplied.</p>}
                  </div>
                  <div className="table-wrap border-t border-slate-800 xl:border-l xl:border-t-0">
                    <table className="data-table min-w-[430px]">
                      <thead><tr><th>Bowler</th><th>Overs</th><th>M</th><th>R</th><th>W</th></tr></thead>
                      <tbody>{bowling.map((entry) => <tr key={entry.id}>
                        <td><Link className="text-slate-200 hover:text-lime-200" to={`/players/${entry.player_id}`}>{playerName(entry.player_id)}</Link></td><td>{entry.overs ?? "—"}</td><td>{formatNumber(entry.maidens)}</td><td>{formatNumber(entry.runs_conceded)}</td><td>{entry.wickets}</td>
                      </tr>)}</tbody>
                    </table>
                    {bowling.length === 0 && <p className="px-4 py-4 text-xs text-slate-500">No bowling scorecard supplied.</p>}
                  </div>
                </div>
              </Surface>
            );
          })}
          {scorecard.data.deliveries.length > 0 && (
            <details className="surface p-5">
              <summary className="cursor-pointer text-sm font-semibold text-white">
                Ball-by-ball events <span className="ml-2 text-xs font-normal text-slate-500">{scorecard.data.deliveries.length} stored deliveries</span>
              </summary>
              <div className="table-wrap mt-4">
                <table className="data-table min-w-[700px]">
                  <thead><tr><th>Innings</th><th>Over.ball</th><th>Batter</th><th>Bowler</th><th>Runs</th><th>Extras</th><th>Total</th></tr></thead>
                  <tbody>{scorecard.data.deliveries.map((ball) => <tr key={ball.id}>
                    <td>{ball.innings_number}</td><td>{ball.over_number}.{ball.delivery_number}</td><td>{playerName(ball.batter_id)}</td><td>{playerName(ball.bowler_id)}</td><td>{ball.batter_runs}</td><td>{ball.extras}</td><td>{ball.total_runs}</td>
                  </tr>)}</tbody>
                </table>
              </div>
            </details>
          )}
        </div>
      )}
    </>
  );
}

export function MatchesPage() {
  const { matchId } = useParams();
  const id = Number(matchId);
  if (!matchId) return <MatchDirectory />;
  if (!Number.isSafeInteger(id) || id < 1) return <EmptyState title="Invalid match identifier" />;
  return <MatchDetail id={id} />;
}
