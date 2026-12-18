import { useState } from "react";
import {
  Activity,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  CircleDot,
  GitCompareArrows,
  ListOrdered,
  Menu,
  Shield,
  Sparkles,
  Trophy,
  UsersRound,
  X,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { PlayerPicker } from "./PlayerPicker";

const navItems = [
  { to: "/", label: "Dashboard", icon: Activity, end: true },
  { to: "/players", label: "Players", icon: UsersRound },
  { to: "/teams", label: "Teams", icon: Shield },
  { to: "/matches", label: "Matches", icon: CircleDot },
  { to: "/statistics", label: "Statistics", icon: BarChart3 },
  { to: "/records", label: "Records", icon: Trophy },
  { to: "/leaderboards", label: "Leaderboards", icon: ListOrdered },
  { to: "/compare", label: "Compare", icon: GitCompareArrows },
];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  const sidebar = (
    <>
      <div className="flex h-[76px] items-center gap-3 border-b border-slate-800/80 px-5">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-lime-300 text-slate-950">
          <Sparkles size={21} strokeWidth={2.2} />
        </span>
        <div>
          <p className="font-bold tracking-tight text-white">CRICKETVERSE</p>
          <p className="text-[10px] uppercase tracking-[0.19em] text-slate-500">Intelligence platform</p>
        </div>
        <button
          aria-label="Close navigation"
          className="ml-auto rounded-lg p-2 text-slate-400 md:hidden"
          onClick={() => setMobileOpen(false)}
          type="button"
        >
          <X size={18} />
        </button>
      </div>
      <div className="px-3 py-5">
        <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-600">Workspace</p>
        <nav className="space-y-1">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              className={({ isActive }) =>
                `nav-link ${isActive ? "nav-link-active" : ""}`
              }
              end={end}
              key={to}
              onClick={() => setMobileOpen(false)}
              to={to}
            >
              <Icon size={17} strokeWidth={1.8} />
              <span>{label}</span>
              {label === "Players" && <ChevronRight className="ml-auto opacity-50" size={14} />}
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="mt-auto border-t border-slate-800/80 p-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
          <p className="text-xs font-medium text-slate-300">Data integrity first</p>
          <p className="mt-1 text-[11px] leading-5 text-slate-500">
            Profiles and records appear only when supplied by the connected database.
          </p>
        </div>
      </div>
    </>
  );

  return (
    <div className="min-h-screen bg-app text-slate-100">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[252px] flex-col border-r border-slate-800/80 bg-[#0a101a] md:flex">
        {sidebar}
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 bg-black/70 md:hidden" onClick={() => setMobileOpen(false)}>
          <aside
            className="flex h-full w-[min(84vw,300px)] flex-col border-r border-slate-800 bg-[#0a101a]"
            onClick={(event) => event.stopPropagation()}
          >
            {sidebar}
          </aside>
        </div>
      )}
      <div className="md:pl-[252px]">
        <header className="sticky top-0 z-20 flex h-[76px] items-center gap-3 border-b border-slate-800/80 bg-[#080d16]/90 px-4 backdrop-blur-xl sm:px-7">
          <button
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            className="rounded-lg border border-slate-800 p-2 text-slate-300 md:hidden"
            onClick={() => setMobileOpen((open) => !open)}
            type="button"
          >
            {mobileOpen ? <ChevronLeft size={18} /> : <Menu size={18} />}
          </button>
          <div className="hidden min-w-0 flex-1 sm:block">
            <p className="text-xs text-slate-500">Explore verified cricket data</p>
          </div>
          <div className="ml-auto w-full max-w-[360px] sm:ml-0">
            <PlayerPicker
              label="Global player search"
              onSelect={(player) => navigate(`/players/${player.id}`)}
            />
          </div>
        </header>
        <main className="mx-auto max-w-[1480px] px-4 py-7 sm:px-7 sm:py-9 lg:px-10">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
