import { useState } from "react";
import { Search, UserRound } from "lucide-react";
import { cricketApi } from "../lib/api";
import { useApiQuery } from "../hooks/useApiQuery";
import type { Player } from "../types/api";

export function PlayerPicker({
  label,
  onSelect,
  selected,
}: {
  label: string;
  onSelect: (player: Player) => void;
  selected?: Player | null;
}) {
  const [query, setQuery] = useState("");
  const term = query.trim();
  const result = useApiQuery(
    `player-picker:${term}`,
    (signal) => (term.length >= 2 ? cricketApi.searchPlayers(term, undefined, signal) : Promise.resolve([])),
  );

  return (
    <div className="relative">
      <label className="mb-2 block text-xs font-medium uppercase tracking-wide text-slate-500">{label}</label>
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
        <input
          aria-label={label}
          className="input w-full pl-10"
          onChange={(event) => setQuery(event.target.value)}
          placeholder={selected?.full_name ?? "Search player names..."}
          value={query}
        />
      </div>
      {term.length >= 2 && (
        <div className="absolute z-30 mt-2 max-h-72 w-full overflow-auto rounded-xl border border-slate-700 bg-slate-900 p-1 shadow-2xl">
          {result.loading && <p className="px-3 py-3 text-sm text-slate-400">Searching the player index...</p>}
          {result.error && <p className="px-3 py-3 text-sm text-amber-300">{result.error}</p>}
          {!result.loading && !result.error && result.data?.length === 0 && (
            <p className="px-3 py-3 text-sm text-slate-400">No matching players in the current database.</p>
          )}
          {result.data?.map((player) => (
            <button
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left hover:bg-slate-800"
              key={player.id}
              onClick={() => {
                onSelect(player);
                setQuery("");
              }}
              type="button"
            >
              <span className="grid h-8 w-8 place-items-center rounded-full bg-slate-800 text-lime-300">
                <UserRound size={16} />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-sm font-medium text-slate-100">{player.full_name}</span>
                <span className="text-xs text-slate-500">
                  {[player.country_code, player.gender].filter(Boolean).join(" · ")}
                </span>
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
