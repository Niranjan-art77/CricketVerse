import { useMemo, useState } from "react";
import { ArrowLeft, ChevronRight, Shield, UsersRound } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { humanize } from "../lib/format";
import type { Team } from "../types/api";

function TeamDirectory() {
  const [gender, setGender] = useState("");
  const [teamType, setTeamType] = useState("");
  const [country, setCountry] = useState("");
  const query = useMemo(() => ({ gender, teamType, country: country.trim().toUpperCase() }), [gender, teamType, country]);
  const teams = useApiQuery(`teams:${JSON.stringify(query)}`, (signal) =>
    cricketApi.teams({
      gender: query.gender || undefined,
      team_type: query.teamType || undefined,
      country: query.country || undefined,
      limit: 100,
      offset: 0,
    }, signal),
  );

  return (
    <>
      <PageHeading eyebrow="Teams" title="Team directory" description="Browse teams recorded in the CricketVerse database." />
      <Surface className="mb-5 grid gap-3 p-4 sm:grid-cols-3">
        <select aria-label="Filter teams by gender" className="select" onChange={(event) => setGender(event.target.value)} value={gender}>
          <option value="">All genders</option><option value="men">Men</option><option value="women">Women</option><option value="mixed">Mixed</option>
        </select>
        <select aria-label="Filter teams by type" className="select" onChange={(event) => setTeamType(event.target.value)} value={teamType}>
          <option value="">All team types</option><option value="international">International</option><option value="domestic">Domestic</option><option value="franchise">Franchise</option><option value="club">Club</option>
        </select>
        <input aria-label="Filter teams by country code" className="input" maxLength={3} onChange={(event) => setCountry(event.target.value)} placeholder="Country code" value={country} />
      </Surface>
      <Surface className="p-5">
        {teams.loading && <LoadingState />}
        {teams.error && <ErrorState message={teams.error} onRetry={teams.refresh} />}
        {teams.data?.length === 0 && <EmptyState title="No teams match these filters" description="Team records will appear after a verified or attributed import." />}
        {teams.data && teams.data.length > 0 && (
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {teams.data.map((team) => <TeamCard key={team.id} team={team} />)}
          </div>
        )}
      </Surface>
    </>
  );
}

function TeamCard({ team }: { team: Team }) {
  return (
    <Link className="group rounded-xl border border-slate-800 bg-slate-950/25 p-4 transition hover:border-slate-600 hover:bg-slate-900/70" to={`/teams/${team.id}`}>
      <div className="flex items-start justify-between gap-3">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-slate-800 text-lime-200"><Shield size={18} /></span>
        <ChevronRight className="text-slate-600 transition group-hover:translate-x-1 group-hover:text-lime-200" size={17} />
      </div>
      <p className="mt-4 font-semibold text-slate-100">{team.name}</p>
      <p className="mt-1 text-xs text-slate-500">{[team.country_code, humanize(team.gender), humanize(team.team_type)].filter(Boolean).join(" · ")}</p>
    </Link>
  );
}

function TeamDetail({ id }: { id: number }) {
  const roster = useApiQuery(`team-roster:${id}`, (signal) => cricketApi.teamRoster(id, signal));
  if (roster.loading) return <LoadingState label="Loading team and roster..." />;
  if (roster.error) return <ErrorState message={roster.error} onRetry={roster.refresh} />;
  if (!roster.data) return <EmptyState title="Team profile unavailable" />;

  return (
    <>
      <Link className="mb-5 inline-flex items-center gap-2 text-sm text-slate-400 hover:text-lime-200" to="/teams"><ArrowLeft size={15} /> Back to teams</Link>
      <PageHeading
        eyebrow="Team profile"
        title={roster.data.team.name}
        description={[roster.data.team.country_code, humanize(roster.data.team.gender), humanize(roster.data.team.team_type)].filter(Boolean).join(" · ")}
      />
      <Surface className="p-5">
        <div className="mb-4 flex items-center justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold text-white">Roster and recorded appearances</h2>
            <p className="mt-1 text-xs text-slate-500">The API identifies whether a row came from membership data or a historical match appearance.</p>
          </div>
          <span className="badge"><UsersRound className="mr-1.5" size={12} />{roster.data.members.length} players</span>
        </div>
        {roster.data.members.length === 0 ? (
          <EmptyState title="No roster entries recorded" description="Team membership or match appearance data has not been imported." />
        ) : (
          <div className="table-wrap">
            <table className="data-table min-w-[620px]">
              <thead><tr><th>Player</th><th>Source type</th><th>From</th><th>To</th></tr></thead>
              <tbody>{roster.data.members.map((member) => (
                <tr key={`${member.player_id}-${member.source}`}>
                  <td><Link className="font-medium text-slate-200 hover:text-lime-200" to={`/players/${member.player_id}`}>{member.full_name}</Link></td>
                  <td>{humanize(member.source)}</td>
                  <td>{member.start_date || "—"}</td>
                  <td>{member.end_date || "—"}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </Surface>
    </>
  );
}

export function TeamsPage() {
  const { teamId } = useParams();
  const id = Number(teamId);
  if (!teamId) return <TeamDirectory />;
  if (!Number.isSafeInteger(id) || id < 1) return <EmptyState title="Invalid team identifier" />;
  return <TeamDetail id={id} />;
}
