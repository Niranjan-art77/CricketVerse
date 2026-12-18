import { useMemo, useState } from "react";
import { ArrowDownUp, ChevronLeft, ChevronRight, Search, SlidersHorizontal, UserRound } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { humanize } from "../lib/format";
import type { Player, PlayerStatus, PlayingRole } from "../types/api";

const pageSize = 24;
const roles: PlayingRole[] = ["batter", "bowler", "all_rounder", "wicket_keeper", "wicket_keeper_batter"];
const statuses: PlayerStatus[] = ["active", "retired", "unknown"];

function PlayerRow({ player }: { player: Player }) {
  const profile = player.profile;
  return (
    <tr>
      <td>
        <Link className="flex min-w-[190px] items-center gap-3" to={`/players/${player.id}`}>
          {profile?.profile_image_url ? (
            <img alt="" className="h-9 w-9 rounded-full object-cover" loading="lazy" src={profile.profile_image_url} />
          ) : (
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-slate-800 text-lime-200"><UserRound size={16} /></span>
          )}
          <span className="min-w-0">
            <span className="block truncate font-medium text-slate-100 hover:text-lime-200">{player.full_name}</span>
            <span className="text-xs text-slate-500">Profile #{player.id}</span>
          </span>
        </Link>
      </td>
      <td><span className="text-slate-300">{player.country_code || "—"}</span></td>
      <td><span className="text-slate-300">{profile ? humanize(profile.playing_role) : "—"}</span></td>
      <td><span className="text-slate-300">{profile?.batting_style || "—"}</span></td>
      <td><span className="badge">{humanize(player.gender)}</span></td>
      <td><span className="badge">{profile ? humanize(profile.status) : "Not recorded"}</span></td>
    </tr>
  );
}

export function PlayersPage() {
  const [search, setSearch] = useState("");
  const [gender, setGender] = useState("");
  const [country, setCountry] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState("");
  const [format, setFormat] = useState("");
  const [competition, setCompetition] = useState("");
  const [battingStyle, setBattingStyle] = useState("");
  const [bowlingStyle, setBowlingStyle] = useState("");
  const [sortBy, setSortBy] = useState("full_name");
  const [sortOrder, setSortOrder] = useState("asc");
  const [page, setPage] = useState(0);

  const formats = useApiQuery("players:formats", (signal) => cricketApi.formats(signal));
  const competitions = useApiQuery("players:competitions", (signal) => cricketApi.competitions(signal));
  const query = useMemo(() => ({
    search: search.trim(),
    gender,
    country: country.trim(),
    role,
    status,
    format,
    competition,
    battingStyle: battingStyle.trim(),
    bowlingStyle: bowlingStyle.trim(),
    sortBy,
    sortOrder,
    page,
  }), [search, gender, country, role, status, format, competition, battingStyle, bowlingStyle, sortBy, sortOrder, page]);
  const key = JSON.stringify(query);
  const result = useApiQuery(`players:${key}`, (signal) => {
    const params = {
      gender: query.gender || undefined,
      country: query.country || undefined,
      role: query.role || undefined,
      status: query.status || undefined,
      format: query.format || undefined,
      competition: query.competition || undefined,
      batting_style: query.battingStyle || undefined,
      bowling_style: query.bowlingStyle || undefined,
      sort_by: query.sortBy,
      sort_order: query.sortOrder,
      limit: pageSize,
      offset: query.page * pageSize,
    };
    return query.search
      ? cricketApi.searchPlayers(query.search, { ...params, limit: pageSize, offset: query.page * pageSize }, signal)
      : cricketApi.players(params, signal);
  });

  const update = (setter: (value: string) => void) => (value: string) => {
    setter(value);
    setPage(0);
  };
  const clearFilters = () => {
    setSearch("");
    setGender("");
    setCountry("");
    setRole("");
    setStatus("");
    setFormat("");
    setCompetition("");
    setBattingStyle("");
    setBowlingStyle("");
    setSortBy("full_name");
    setSortOrder("asc");
    setPage(0);
  };

  return (
    <>
      <PageHeading
        eyebrow="Player directory"
        title="Global player explorer"
        description="Search and filter the player profiles currently stored in your database. Missing profile fields are left unfilled."
      />
      <Surface className="mb-5 p-4 sm:p-5">
        <div className="mb-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
          <SlidersHorizontal size={15} /> Directory filters
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <label className="relative">
            <span className="sr-only">Search players</span>
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input className="input w-full pl-9" onChange={(event) => update(setSearch)(event.target.value)} placeholder="Search name..." value={search} />
          </label>
          <select aria-label="Gender" className="select" onChange={(event) => update(setGender)(event.target.value)} value={gender}>
            <option value="">All genders</option><option value="men">Men</option><option value="women">Women</option>
          </select>
          <input aria-label="Country code" className="input" maxLength={3} onChange={(event) => update(setCountry)(event.target.value.toUpperCase())} placeholder="Country code (e.g. IND)" value={country} />
          <select aria-label="Playing role" className="select" onChange={(event) => update(setRole)(event.target.value)} value={role}>
            <option value="">All roles</option>{roles.map((item) => <option key={item} value={item}>{humanize(item)}</option>)}
          </select>
          <input aria-label="Batting style" className="input" onChange={(event) => update(setBattingStyle)(event.target.value)} placeholder="Batting style..." value={battingStyle} />
          <input aria-label="Bowling style" className="input" onChange={(event) => update(setBowlingStyle)(event.target.value)} placeholder="Bowling style..." value={bowlingStyle} />
          <select aria-label="Career status" className="select" onChange={(event) => update(setStatus)(event.target.value)} value={status}>
            <option value="">All career statuses</option>{statuses.map((item) => <option key={item} value={item}>{humanize(item)}</option>)}
          </select>
          <select aria-label="Format" className="select" onChange={(event) => update(setFormat)(event.target.value)} value={format}>
            <option value="">All formats</option>{formats.data?.map((item) => <option key={item.id} value={item.code}>{item.name}</option>)}
          </select>
          <select aria-label="Competition" className="select" onChange={(event) => update(setCompetition)(event.target.value)} value={competition}>
            <option value="">All competitions</option>{competitions.data?.map((item) => <option key={item.id} value={item.name}>{item.name}</option>)}
          </select>
          <select aria-label="Sort players by" className="select" onChange={(event) => update(setSortBy)(event.target.value)} value={sortBy}>
            <option value="full_name">Sort: name</option><option value="country_code">Sort: country</option><option value="gender">Sort: gender</option><option value="id">Sort: ID</option>
          </select>
          <button className="button-secondary" onClick={() => update(setSortOrder)(sortOrder === "asc" ? "desc" : "asc")} type="button">
            <ArrowDownUp size={15} /> {sortOrder === "asc" ? "Ascending" : "Descending"}
          </button>
          <button className="button-secondary" onClick={clearFilters} type="button">Clear filters</button>
        </div>
      </Surface>

      <Surface className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 px-5 py-4">
          <div>
            <p className="text-sm font-semibold text-white">Players</p>
            <p className="mt-1 text-xs text-slate-500">
              {result.data ? `${result.data.length} result${result.data.length === 1 ? "" : "s"} on this page` : "Database results"}
              {" · "}page {page + 1}
            </p>
          </div>
          <div className="flex gap-2">
            <button className="button-secondary" disabled={page === 0} onClick={() => setPage((value) => Math.max(0, value - 1))} type="button">
              <ChevronLeft size={15} /> Previous
            </button>
            <button className="button-secondary" disabled={!result.data || result.data.length < pageSize} onClick={() => setPage((value) => value + 1)} type="button">
              Next <ChevronRight size={15} />
            </button>
          </div>
        </div>
        {result.loading && <LoadingState label="Searching player records..." />}
        {result.error && <ErrorState message={result.error} onRetry={result.refresh} />}
        {result.data?.length === 0 && <EmptyState title="No players match these filters" description="Try a different search or clear some filters." />}
        {result.data && result.data.length > 0 && (
          <div className="table-wrap">
            <table className="data-table min-w-[860px]">
              <thead><tr><th>Player</th><th>Country</th><th>Role</th><th>Batting style</th><th>Gender</th><th>Status</th></tr></thead>
              <tbody>{result.data.map((player) => <PlayerRow key={player.id} player={player} />)}</tbody>
            </table>
          </div>
        )}
      </Surface>
      <p className="mt-3 text-xs text-slate-600">Pagination uses the API&apos;s offset/limit results; total database counts are not provided by the current API.</p>
    </>
  );
}
