import { useMemo, useState } from "react";
import { GitCompareArrows } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PlayerPicker } from "../components/PlayerPicker";
import { EmptyState, LoadingState, PageHeading, Surface } from "../components/ui";
import { useApiQuery } from "../hooks/useApiQuery";
import { cricketApi } from "../lib/api";
import { formatNumber, humanize, sourceLabel } from "../lib/format";
import type { Player, PlayerStatistics } from "../types/api";

function careerRow(rows: PlayerStatistics[]): PlayerStatistics | undefined {
  return rows.find((row) => row.scope === "career" && row.format_id === null)
    ?? rows.find((row) => row.scope === "career");
}

export function ComparePage() {
  const [first, setFirst] = useState<Player | null>(null);
  const [second, setSecond] = useState<Player | null>(null);
  const queryKey = first && second ? `compare:${first.id}:${second.id}` : "compare:unselected";
  const comparison = useApiQuery(queryKey, async (signal) => {
    if (!first || !second) return null;
    const [firstStats, secondStats, formats] = await Promise.all([
      cricketApi.playerStatistics(first.id, signal),
      cricketApi.playerStatistics(second.id, signal),
      cricketApi.formats(signal),
    ]);
    return {
      first: firstStats,
      second: secondStats,
      formatNames: new Map(formats.map((format) => [format.id, format.name])),
    };
  });

  const firstCareer = useMemo(() => careerRow(comparison.data?.first ?? []), [comparison.data]);
  const secondCareer = useMemo(() => careerRow(comparison.data?.second ?? []), [comparison.data]);
  const metrics = [
    ["Matches", firstCareer?.batting_matches ?? firstCareer?.bowling_matches, secondCareer?.batting_matches ?? secondCareer?.bowling_matches, 0],
    ["Runs", firstCareer?.runs, secondCareer?.runs, 0],
    ["Batting average", firstCareer?.batting_average, secondCareer?.batting_average, 2],
    ["Strike rate", firstCareer?.batting_strike_rate, secondCareer?.batting_strike_rate, 2],
    ["Centuries", firstCareer?.centuries, secondCareer?.centuries, 0],
    ["Half-centuries", firstCareer?.half_centuries, secondCareer?.half_centuries, 0],
    ["Wickets", firstCareer?.wickets, secondCareer?.wickets, 0],
    ["Bowling average", firstCareer?.bowling_average, secondCareer?.bowling_average, 2],
    ["Economy", firstCareer?.economy, secondCareer?.economy, 2],
  ] as const;
  const formatIds = new Set([
    ...(comparison.data?.first ?? []).filter((row) => row.scope === "format").map((row) => row.format_id),
    ...(comparison.data?.second ?? []).filter((row) => row.scope === "format").map((row) => row.format_id),
  ]);
  const formatComparison = [...formatIds].filter((id): id is number => id !== null).map((formatId) => {
    const a = comparison.data?.first.find((row) => row.scope === "format" && row.format_id === formatId);
    const b = comparison.data?.second.find((row) => row.scope === "format" && row.format_id === formatId);
    return {
      format: comparison.data?.formatNames.get(formatId) || `Format #${formatId}`,
      firstRuns: a?.runs,
      secondRuns: b?.runs,
      firstWickets: a?.wickets,
      secondWickets: b?.wickets,
    };
  });
  const runsByFormat = formatComparison.filter(
    ({ firstRuns, secondRuns }) => firstRuns !== null && firstRuns !== undefined || secondRuns !== null && secondRuns !== undefined,
  );
  const wicketsByFormat = formatComparison.filter(
    ({ firstWickets, secondWickets }) => firstWickets !== null && firstWickets !== undefined || secondWickets !== null && secondWickets !== undefined,
  );

  return (
    <>
      <PageHeading
        eyebrow="Player comparison"
        title="Compare careers"
        description="Choose two players to compare metrics available in stored career and format summaries."
      />
      <Surface className="grid gap-5 p-5 md:grid-cols-2">
        <PlayerPicker label="First player" onSelect={setFirst} selected={first} />
        <PlayerPicker label="Second player" onSelect={setSecond} selected={second} />
      </Surface>
      {first && second && first.id === second.id && (
        <p className="mt-3 text-sm text-amber-300">Choose two different players for a meaningful comparison.</p>
      )}
      {first && second && first.id !== second.id && (
        <>
          {comparison.loading && <Surface className="mt-5 p-4"><LoadingState label="Loading stored career statistics..." /></Surface>}
          {comparison.error && <Surface className="mt-5 p-4"><p className="text-sm text-amber-300">{comparison.error}</p></Surface>}
          {comparison.data && (
            <>
              <Surface className="mt-5 overflow-hidden">
                <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 border-b border-slate-800 p-5">
                  <div>
                    <p className="text-xs text-slate-500">PLAYER 01</p>
                    <p className="mt-1 truncate font-semibold text-white">{first.full_name}</p>
                    <p className="mt-1 text-[11px] text-slate-500">{firstCareer ? `${humanize(firstCareer.data_status)} · ${sourceLabel(firstCareer.source_name)}` : "No career summary recorded"}</p>
                  </div>
                  <span className="grid h-9 w-9 place-items-center rounded-full bg-lime-300/10 text-lime-200"><GitCompareArrows size={17} /></span>
                  <div className="text-right">
                    <p className="text-xs text-slate-500">PLAYER 02</p>
                    <p className="mt-1 truncate font-semibold text-white">{second.full_name}</p>
                    <p className="mt-1 text-[11px] text-slate-500">{secondCareer ? `${humanize(secondCareer.data_status)} · ${sourceLabel(secondCareer.source_name)}` : "No career summary recorded"}</p>
                  </div>
                </div>
                {metrics.every(([, a, b]) => (a === null || a === undefined) && (b === null || b === undefined)) ? (
                  <EmptyState title="No career summary available" description="The database has no career-level statistics for these players yet." />
                ) : (
                  <div className="table-wrap">
                    <table className="data-table min-w-[520px]">
                      <thead><tr><th>Metric</th><th>{first.full_name}</th><th>{second.full_name}</th></tr></thead>
                      <tbody>{metrics.filter(([, a, b]) => a !== null && a !== undefined || b !== null && b !== undefined).map(([label, a, b, digits]) => (
                        <tr key={label}><td className="text-slate-400">{label}</td><td>{formatNumber(a, digits)}</td><td>{formatNumber(b, digits)}</td></tr>
                      ))}</tbody>
                    </table>
                  </div>
                )}
              </Surface>
              {(runsByFormat.length > 0 || wicketsByFormat.length > 0) && (
                <div className="mt-5 grid gap-5 xl:grid-cols-2">
                  {runsByFormat.length > 0 && <Surface className="p-5">
                    <p className="text-sm font-semibold text-white">Runs by format</p>
                    <div className="mt-5 h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={runsByFormat} margin={{ left: 0, right: 12, top: 8, bottom: 8 }}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="format" axisLine={false} tickLine={false} /><YAxis axisLine={false} tickLine={false} />
                          <Tooltip contentStyle={{ background: "#0c1421", border: "1px solid #334155", borderRadius: 10 }} />
                          <Bar dataKey="firstRuns" name={first.full_name} fill="#c4f06a" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="secondRuns" name={second.full_name} fill="#4a8f83" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </Surface>}
                  {wicketsByFormat.length > 0 && <Surface className="p-5">
                    <p className="text-sm font-semibold text-white">Wickets by format</p>
                    <div className="mt-5 h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={wicketsByFormat} margin={{ left: 0, right: 12, top: 8, bottom: 8 }}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="format" axisLine={false} tickLine={false} /><YAxis axisLine={false} tickLine={false} />
                          <Tooltip contentStyle={{ background: "#0c1421", border: "1px solid #334155", borderRadius: 10 }} />
                          <Bar dataKey="firstWickets" name={first.full_name} fill="#c4f06a" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="secondWickets" name={second.full_name} fill="#4a8f83" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </Surface>}
                </div>
              )}
            </>
          )}
        </>
      )}
      {(!first || !second) && (
        <Surface className="mt-5 p-5"><EmptyState title="Select two players to begin" description="Searches use the existing player directory; no example players are preloaded." /></Surface>
      )}
    </>
  );
}
