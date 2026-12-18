import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Clock9, LogOut, RefreshCw, Activity } from "lucide-react";
import { useAuth } from "../store/auth";
import AICopilot from "../components/AICopilot";
import DataSyncModal from "../components/DataSyncModal";
import PerformanceModal from "../components/PerformanceModal";
import "./shell.css";

const PAGE_META: Record<string, { label: string; icon: string }> = {
  data_lab: { label: "مختبر البيانات", icon: "flask-conical" },
  logic_engine: { label: "مدقّق المنطق", icon: "scan-line" },
  insights_hub: { label: "مركز الرؤى", icon: "layout-dashboard" },
  semantic: { label: "الطبقة الدلالية", icon: "layers" },
  forecasting: { label: "التنبؤ", icon: "trending-up" },
  command_center: { label: "مركز التحكم", icon: "sliders-horizontal" },
  research_lab: { label: "مختبر الأبحاث", icon: "microscope" },
  settings: { label: "الإعدادات", icon: "settings-2" },
};

export default function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  
  const [showSync, setShowSync] = useState(false);
  const [showPerf, setShowPerf] = useState(false);

  if (!user) return null;

  const initials = user.email.slice(0, 2).toUpperCase();

  return (
    <div className="app">
      <nav className="nav">
        <div className="nav-inner">
          <div className="brand">
            <div className="brand-mark"><Clock9 size={19} /></div>
            <div>
              <div className="brand-name">الساعة المهمة</div>
              <div className="brand-sub">DATA DECISION ENGINE</div>
            </div>
          </div>
          <div className="nav-links">
            {user.allowed_pages.map((p) => (
              <NavLink key={p} to={`/${p}`}
                className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
                {PAGE_META[p]?.label ?? p}
              </NavLink>
            ))}
          </div>
          <div className="nav-right">
            <button className="icon-btn" title="مزامنة البيانات" onClick={() => setShowSync(true)}>
              <RefreshCw size={18} />
            </button>
            <button className="icon-btn" title="مراقبة الأداء" onClick={() => setShowPerf(true)}>
              <Activity size={18} />
            </button>
            <select className="lang" value={i18n.language}
                    onChange={(e) => i18n.changeLanguage(e.target.value)}>
              <option value="ar">عربي</option>
              <option value="en">EN</option>
              <option value="fr">FR</option>
              <option value="zh">中文</option>
            </select>
            <div className="role-badge"><span className="role-dot" /> {user.role}</div>
            <div className="avatar">{initials}</div>
            <button className="logout" title="خروج"
                    onClick={() => { logout(); navigate("/"); }}>
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </nav>
      <main className="wrap"><Outlet /></main>
      <AICopilot />
      {showSync && <DataSyncModal onClose={() => setShowSync(false)} />}
      {showPerf && <PerformanceModal onClose={() => setShowPerf(false)} />}
    </div>
  );
}