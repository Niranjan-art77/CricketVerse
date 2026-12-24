import { ArrowUpRight, Database, ExternalLink, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { formatDate, formatNumber, humanize, sourceLabel } from "../lib/format";
import type { CricketMatch, DataSource, LeaderboardEntry } from "../types/api";
import { EmptyState, ErrorState, LoadingState, PageHeading, Surface } from "../components/ui";

function MatchFeed({ rows }: { rows: CricketMatch[] }) {
  if (!rows.length) {
    return <EmptyState title="No matches in the database yet" description="Imported match data will appear here when available." />;
  }
  return (
    <div className="divide-y divide-slate-800/80">
      {rows.map((match) => (
        <Link className="flex items-center justify-between gap-4 py-4 first:pt-1 last:pb-1" key={match.id} to={`/matches/${match.id}`}>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-slate-100">
              {match.home_team_id ? `Team #${match.home_team_id}` : "Team not recorded"}
              <span className="mx-2 text-slate-600">vs</span>
              {match.away_team_id ? `Team #${match.away_team_id}` : "Team not recorded"}
            </p>
            <p className="mt-1 truncate text-xs text-slate-500">
              {formatDate(match.match_date)} · {match.venue || "Venue not recorded"}
            </p>
          </div>
          <span className="badge shrink-0">{humanize(match.status)}</span>
        </Link>
      ))}
    </div>
  );
}

function LeaderPreview({ entries, label }: { entries: LeaderboardEntry[]; label: string }) {
  if (!entries.length) return <p className="py-4 text-sm text-slate-500">No verified rows available.</p>;
  return (
    <div className="space-y-3">
      {entries.slice(0, 5).map((entry) => (
        <Link className="flex items-center justify-between gap-3 rounded-lg px-2 py-2 hover:bg-slate-800/60" key={entry.player_id} to={`/players/${entry.player_id}`}>
          <span className="text-sm text-slate-300">Player #{entry.player_id}</span>
          <span className="text-sm font-semibold text-lime-200">
            {label === "Wickets" ? formatNumber(entry.value ?? entry.wickets) : formatNumber(entry.value)}
          </span>
        </Link>
      ))}
    </div>
  );
}

export function DashboardPage() {
  const health = useApiQuery("dashboard:health", (signal) => cricketApi.health(signal));
  const readiness = useApiQuery("dashboard:readiness", (signal) => cricketApi.readiness(signal));
  const matches = useApiQuery("dashboard:matches", (signal) =>
    cricketApi.matches({ limit: 6, sort_by: "match_date", sort_order: "desc" }, signal),
  );
  const runLeaders = useApiQuery("dashboard:runs", (signal) =>
    cricketApi.leaderboard({ metric: "highest_run_scorers", limit: 5 }, signal),
  );
  const wicketLeaders = useApiQuery("dashboard:wickets", (signal) =>
    cricketApi.leaderboard({ metric: "highest_wicket_takers", limit: 5 }, signal),
  );
  const sources = useApiQuery("dashboard:sources", (signal) => cricketApi.dataSources(signal));
  const activeSources = (sources.data ?? []).filter((source: DataSource) => source.status === "available");
  const dataQueries = [matches, runLeaders, wicketLeaders];
  const dataQueriesLoading = dataQueries.some((query) => query.loading);
  const dataQueriesFailed = dataQueries.some((query) => query.error);
  const apiAvailable = health.data?.status === "ok";
  const databaseAvailable = readiness.data?.status === "ready";
  const serviceLoading = health.loading || readiness.loading || dataQueriesLoading;
  const statusLabel = serviceLoading
    ? "Checking service"
    : !apiAvailable
      ? "API unavailable"
      : !databaseAvailable || dataQueriesFailed
        ? "Database/data unavailable"
        : dataQueries.every((query) => query.data?.length === 0)
          ? "Database ready · no records"
          : "Database data available";
  const statusGood = !serviceLoading && apiAvailable && databaseAvailable && !dataQueriesFailed;

  return (
    <>
      <PageHeading
        eyebrow="Cricket intelligence"
        title="The game, in context."
        description="A source-aware view of the players, matches and records currently present in your CricketVerse database."
        action={
          <div className={`badge ${statusGood ? "badge-verified" : ""}`}>
            <span className={`mr-2 h-1.5 w-1.5 rounded-full ${statusGood ? "bg-lime-300" : "bg-slate-500"}`} />
            {statusLabel}
          </div>
        }
      />

      <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        <Surface className="p-5 sm:p-6">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="text-sm font-semibold text-white">Recent match records</p>
              <p className="mt-1 text-xs text-slate-500">Newest indexed matches returned by the API</p>
            </div>
            <Link className="inline-flex items-center gap-1 text-xs text-lime-200 hover:text-lime-100" to="/matches">
              Browse matches <ArrowUpRight size={14} />
            </Link>
          </div>
          {matches.loading ? <LoadingState label="Loading stored matches..." /> : null}
          {matches.error ? <ErrorState message={matches.error} onRetry={matches.refresh} /> : null}
          {matches.data && <MatchFeed rows={matches.data} />}
        </Surface>

        <Surface className="p-5 sm:p-6">
          <div className="mb-5 flex items-center gap-3">
            <span className="grid h-9 w-9 place-items-center rounded-lg bg-lime-300/10 text-lime-200"><Database size={18} /></span>
            <div>
              <p className="text-sm font-semibold text-white">Data source registry</p>
              <p className="mt-1 text-xs text-slate-500">
                {sources.loading ? "Checking source status..." : `${activeSources.length} source${activeSources.length === 1 ? "" : "s"} currently available`}
              </p>
            </div>
          </div>
          {sources.error ? <ErrorState message={sources.error} onRetry={sources.refresh} /> : null}
          {sources.data && (
            <div className="space-y-2">
              {sources.data.map((source) => (
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/25 p-3" key={source.name}>
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-medium text-slate-200">{source.name}</p>
                    <span className={`badge ${source.status === "available" ? "badge-verified" : ""}`}>{humanize(source.status)}</span>
                  </div>
                  <p className="mt-1 text-xs leading-5 text-slate-500">{source.coverage}</p>
                  {source.documentation_url && (
                    <a className="mt-2 inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-lime-200" href={source.documentation_url} rel="noreferrer" target="_blank">
                      Source details <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              ))}
            </div>
          )}
        </Surface>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <Surface className="p-5 sm:p-6">
          <div className="mb-4 flex items-center gap-2">
            <ShieldCheck className="text-lime-300" size={17} />
            <div>
              <p className="text-sm font-semibold text-white">Verified run leaders</p>
              <p className="mt-1 text-xs text-slate-500">From stored career statistics; player IDs link to profiles.</p>
            </div>
          </div>
          {runLeaders.loading ? <LoadingState /> : null}
          {runLeaders.error ? <ErrorState message={runLeaders.error} onRetry={runLeaders.refresh} /> : null}
          {runLeaders.data && <LeaderPreview entries={runLeaders.data} label="Runs" />}
          {!runLeaders.loading && runLeaders.data?.length === 0 && <EmptyState title="No verified run statistics yet" />}
        </Surface>
        <Surface className="p-5 sm:p-6">
          <div className="mb-4 flex items-center gap-2">
            <ShieldCheck className="text-lime-300" size={17} />
            <div>
              <p className="text-sm font-semibold text-white">Verified wicket leaders</p>
              <p className="mt-1 text-xs text-slate-500">Only validated statistics returned by the records API.</p>
            </div>
          </div>
          {wicketLeaders.loading ? <LoadingState /> : null}
          {wicketLeaders.error ? <ErrorState message={wicketLeaders.error} onRetry={wicketLeaders.refresh} /> : null}
          {wicketLeaders.data && <LeaderPreview entries={wicketLeaders.data} label="Wickets" />}
          {!wicketLeaders.loading && wicketLeaders.data?.length === 0 && <EmptyState title="No verified wicket statistics yet" />}
        </Surface>
      </div>

      <p className="mt-5 text-xs leading-5 text-slate-600">
        CricketVerse displays only records supplied by the backend. An empty section means no matching data is currently stored; this dashboard does not imply live scores or complete historical coverage.
        {sources.data?.some((source) => source.attribution) && ` ${sourceLabel(sources.data.find((source) => source.attribution)?.attribution)}`}
      </p>
    </>
  );
}
