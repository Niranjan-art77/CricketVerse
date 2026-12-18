import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";

const ComparePage = lazy(() => import("./pages/ComparePage").then((module) => ({ default: module.ComparePage })));
const DashboardPage = lazy(() => import("./pages/DashboardPage").then((module) => ({ default: module.DashboardPage })));
const MatchesPage = lazy(() => import("./pages/MatchesPage").then((module) => ({ default: module.MatchesPage })));
const PlayerProfilePage = lazy(() => import("./pages/PlayerProfilePage").then((module) => ({ default: module.PlayerProfilePage })));
const PlayersPage = lazy(() => import("./pages/PlayersPage").then((module) => ({ default: module.PlayersPage })));
const RecordsPage = lazy(() => import("./pages/RecordsPage").then((module) => ({ default: module.RecordsPage })));
const StatisticsPage = lazy(() => import("./pages/StatisticsPage").then((module) => ({ default: module.StatisticsPage })));
const TeamsPage = lazy(() => import("./pages/TeamsPage").then((module) => ({ default: module.TeamsPage })));

export default function App() {
  return (
    <Suspense fallback={<div className="grid min-h-screen place-items-center text-sm text-slate-400">Loading CricketVerse...</div>}>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="players" element={<PlayersPage />} />
          <Route path="players/:playerId" element={<PlayerProfilePage />} />
          <Route path="teams" element={<TeamsPage />} />
          <Route path="teams/:teamId" element={<TeamsPage />} />
          <Route path="matches" element={<MatchesPage />} />
          <Route path="matches/:matchId" element={<MatchesPage />} />
          <Route path="statistics" element={<StatisticsPage />} />
          <Route path="leaderboards" element={<StatisticsPage />} />
          <Route path="records" element={<RecordsPage />} />
          <Route path="compare" element={<ComparePage />} />
          <Route path="*" element={<Navigate replace to="/" />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
