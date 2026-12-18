import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./store/auth";
import AppShell from "./layouts/AppShell";
import Login from "./pages/Login";
import DataLab from "./features/lab/DataLab";
import LogicEngine from "./features/logic/LogicEngine";
import InsightsHub from "./features/dashboards/InsightsHub";
import Semantic from "./features/semantic/Semantic";
import Forecasting from "./features/forecasting/Forecasting";
import CommandCenter from "./features/control/CommandCenter";
import Research from "./features/research/Research";
import Settings from "./features/settings/Settings";

const PAGE_COMPONENT: Record<string, any> = {
  data_lab: <DataLab />, logic_engine: <LogicEngine />, insights_hub: <InsightsHub />,
  semantic: <Semantic />, forecasting: <Forecasting />, command_center: <CommandCenter />,
  research_lab: <Research />, settings: <Settings />,
};

export default function AppRoutes() {
  const user = useAuth((s) => s.user);
  if (!user) return <Routes><Route path="*" element={<Login />} /></Routes>;
  return (
    <Routes>
      <Route element={<AppShell />}>
        {user.allowed_pages.map((p) => (
          <Route key={p} path={`/${p}`} element={PAGE_COMPONENT[p]} />
        ))}
        <Route path="*" element={<Navigate to={`/${user.allowed_pages[0]}`} replace />} />
      </Route>
    </Routes>
  );
}