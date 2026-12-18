# الساعة المهمة — Frontend (React + Vite)

# الساعة المهمة · Frontend (React + Vite + TypeScript)
الواجهة الحقيقية المتصلة بالـ API. التصميمات اللي وافقت عليها اتحوّلت لـ React components تنادي الباك. كل صفحة = ملف.
## التقنيات
*   React 18 + Vite + TypeScript
*   react-router-dom (توجيه محمي بـ RBAC)
*   @tanstack/react-query (جلب البيانات) + axios
*   zustand (auth store)
*   ECharts (رسوم) + react-i18next (الترجمة) + lucide-react (أيقونات)

الهيكل والـ client + auth store موجودين في مستند الباك (صفحة frontend scaffold). هنا الـ components الحقيقية المتصلة.

# src/api/hooks.ts

خطافات react-query لكل endpoints الباك. كل شاشة تستخدم الهوك المقابل (مع loading/error تلقائي).

```typescript
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "./client";

const form = (file: File, extra: Record<string, string | number | boolean> = {}) => {
  const fd = new FormData();
  fd.append("file", file);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, String(v)));
  return fd;
};

// ---- cleaning ----
export function useRunCleaning() {
  return useMutation({
    mutationFn: (p: { file: File; iterative_imputation?: boolean; outlier_removal?: boolean; harmonization?: boolean }) =>
      api.post("/cleaning/run", form(p.file, {
        iterative_imputation: p.iterative_imputation ?? false,
        outlier_removal: p.outlier_removal ?? false,
        harmonization: p.harmonization ?? false,
      })).then((r) => r.data),
  });
}

// ---- forecasting ----
export function useRunForecast() {
  return useMutation({
    mutationFn: (p: { file: File; date_col: string; target_col: string; horizon_days?: number; model_type?: string; confidence?: number }) =>
      api.post("/forecasting/run", form(p.file, {
        date_col: p.date_col, target_col: p.target_col,
        horizon_days: p.horizon_days ?? 90, model_type: p.model_type ?? "auto", confidence: p.confidence ?? 0.9,
      })).then((r) => r.data),
  });
}

// ---- semantic ----
export function useAnalyzeSemantic() {
  return useMutation({ mutationFn: (file: File) => api.post("/semantic/analyze", form(file)).then((r) => r.data) });
}
export function useLearnSemantic() {
  return useMutation({
    mutationFn: (p: { column: string; classification: string; is_metric: boolean }) => {
      const fd = new FormData();
      fd.append("column", p.column); fd.append("classification", p.classification); fd.append("is_metric", String(p.is_metric));
      return api.post("/semantic/learn", fd).then((r) => r.data);
    },
  });
}

// ---- dashboards ----
export function useGenerateDashboard() {
  return useMutation({ mutationFn: (file: File) => api.post("/dashboards/generate", form(file)).then((r) => r.data) });
}

// ---- logic auditor ----
export function useAuditLogic() {
  return useMutation({ mutationFn: (file: File) => api.post("/logic/audit", form(file)).then((r) => r.data) });
}

// ---- connectors ----
export function useConnectorDrive() {
  return useMutation({ mutationFn: (url: string) => api.post("/connectors/drive", { url }).then((r) => r.data) });
}

// ---- projects ----
export function useProjects() {
  return useQuery({ queryKey: ["projects"], queryFn: () => api.get("/projects").then((r) => r.data) });
}
export function useSaveProject() {
  return useMutation({ mutationFn: (p: { name: string; state: object; file_name?: string }) => api.post("/projects", p).then((r) => r.data) });
}

// ---- i18n ----
export function useTranslations(lang: string) {
  return useQuery({ queryKey: ["i18n", lang], queryFn: () => api.get(`/i18n/${lang}`).then((r) => r.data) });
}
```

# src/layouts/AppShell.tsx

القشرة الرئيسية: Top Nav يعرض صفحات الدور فقط (من allowed\_pages)، تبديل لغة، وخروج. نفس تصميم البروتوتايب (فاتح، RTL).

```plain
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Clock9, LogOut } from "lucide-react";
import { useAuth } from "../store/auth";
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
    </div>
  );
}
```

ملاحظة: `shell.css` فيه نفس توكنات التصميم (OKLCH، فاتح، RTL) اللي في البروتوتايب.

# src/pages/Login.tsx

شاشة تسجيل الدخول الحقيقية: تستدعي auth.login، تعالج أخطاء قفل الحساب والـ 2FA، وتحوّل لأول صفحة مسموحة. نفس تصميم 01-login.

```plain
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Mail, Lock, ArrowLeft, ShieldAlert } from "lucide-react";
import { useAuth } from "../store/auth";
import "./login.css";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [need2fa, setNeed2fa] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null); setLoading(true);
    try {
      await login(email, password, need2fa ? totp : undefined);
      const first = useAuth.getState().user!.allowed_pages[0];
      navigate(`/${first}`);
    } catch (err: any) {
      const detail = err?.response?.data?.detail ?? "تعذّر تسجيل الدخول";
      if (String(detail).toLowerCase().includes("two-factor")) { setNeed2fa(true); setError("أدخل رمز المصادقة الثنائية"); }
      else setError(detail);
    } finally { setLoading(false); }
  }

  return (
    <div className="login">
      <aside className="brand-side">{/* نفس هيرو البراند من التصميم */}</aside>
      <main className="form-side">
        <form className="card" onSubmit={submit}>
          <h2>تسجيل الدخول</h2>
          <p className="sub">أدخل بياناتك للوصول إلى مساحة العمل</p>

          <label>البريد الإلكتروني</label>
          <div className="input-wrap">
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            <Mail size={18} />
          </div>

          <label>كلمة المرور</label>
          <div className="input-wrap">
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            <Lock size={18} />
          </div>

          {need2fa && (
            <>
              <label>رمز المصادقة الثنائية</label>
              <div className="input-wrap">
                <input inputMode="numeric" value={totp} onChange={(e) => setTotp(e.target.value)} placeholder="123456" />
              </div>
            </>
          )}

          {error && <div className="lock-note"><ShieldAlert size={18} /><span>{error}</span></div>}

          <button className="btn-login" disabled={loading}>
            {loading ? "جارٍ الدخول..." : "دخول المنصة"} <ArrowLeft size={18} />
          </button>
        </form>
      </main>
    </div>
  );
}
```

# src/features/lab/DataLab.tsx

مختبر البيانات الحقيقي: رفع ملف → تشغيل التنظيف عبر الـ API → عرض Health Score + سجل القرارات + المعاينة. بحالات فارغ/تحميل/خطأ.

```tsx
import { useState } from "react";
import { UploadCloud, Sparkles, ScrollText, Loader2 } from "lucide-react";
import { useRunCleaning } from "../../api/hooks";
import "./lab.css";

export default function DataLab() {
  const [file, setFile] = useState<File | null>(null);
  const cleaning = useRunCleaning();
  const result = cleaning.data;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <div className="eyebrow">مختبر البيانات · تنظيف آلي بسجل قرارات</div>
          <h1>مختبر البيانات</h1>
        </div>
        <label className="btn btn-primary">
          <UploadCloud size={16} /> رفع ملف
          <input type="file" accept=".csv,.xlsx,.xls" hidden
                 onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        </label>
      </header>

      {file && !result && (
        <div className="upload-bar">
          <span>{file.name} · {(file.size / 1024 / 1024).toFixed(1)} م.ب</span>
          <button className="btn btn-primary" disabled={cleaning.isPending}
                  onClick={() => cleaning.mutate({ file })}>
            {cleaning.isPending ? <><Loader2 className="spin" size={16} /> جارٍ التنظيف...</> : <><Sparkles size={16} /> تشغيل التنظيف</>}
          </button>
        </div>
      )}

      {cleaning.isError && (
        <div className="error-box">{(cleaning.error as any)?.response?.data?.detail ?? "حدث خطأ أثناء التنظيف"}</div>
      )}

      {!file && !result && (
        <div className="empty">
          <UploadCloud size={38} />
          <h3>ابدأ برفع ملف بيانات</h3>
          <p>CSV أو Excel · سيُنظّف آلياً ويُعرض سجل القرارات</p>
        </div>
      )}

      {result && (
        <div className="grid2">
          <div className="col">
            <div className="panel signals">
              <Signal label="الصفوف قبل" value={result.rows_before.toLocaleString()} />
              <Signal label="الصفوف بعد" value={result.rows_after.toLocaleString()} />
              <Signal label="الأعمدة" value={result.columns} />
              <Signal label="جودة البيانات" value={`${result.health_score}/100`} />
            </div>
            <div className="panel">
              <div className="panel-head"><b>معاينة البيانات النظيفة</b></div>
              <div className="tbl-scroll"><PreviewTable rows={result.preview} /></div>
            </div>
          </div>
          <div className="col">
            <div className="panel">
              <div className="panel-head"><ScrollText size={17} /> <b>سجل قرارات التنظيف</b> <span>{result.decision_log.length}</span></div>
              <div className="log">
                {result.decision_log.map((d: any, i: number) => (
                  <div className="log-item" key={i}>
                    <div className="log-title">{d.step}: {d.action}</div>
                    <div className="log-desc">{d.ai_insight || d.reason} · {d.rows_affected} صف</div>
                  </div>
                ))}
              </div>
            </div>
            <div className="insight">{result.strategy_memo}</div>
          </div>
        </div>
      )}
    </div>
  );
}

const Signal = ({ label, value }: { label: string; value: React.ReactNode }) => (
  <div className="signal"><span className="signal-label">{label}</span><span className="signal-val tnum">{value}</span></div>
);

function PreviewTable({ rows }: { rows: Record<string, string>[] }) {
  if (!rows?.length) return <p className="muted">لا توجد بيانات</p>;
  const cols = Object.keys(rows[0]);
  return (
    <table>
      <thead><tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{cols.map((c) => <td key={c}>{r[c]}</td>)}</tr>)}</tbody>
    </table>
  );
}
```

# src/features/dashboards/InsightsHub.tsx

مركز الرؤى: يرفع ملف → يطلب مواصفات الرسوم من الباك → يرسمها بـ ECharts. الباك بيحجب المالية تلقائياً للموظف (can\_view\_financial).
/

```plain
import { useState } from "react";
import ReactECharts from "echarts-for-react";
import { UploadCloud, Loader2 } from "lucide-react";
import { useGenerateDashboard } from "../../api/hooks";

const PRIMARY = "#6d28d9", TEAL = "#0e9aa7", AMBER = "#e8a13a";

export default function InsightsHub() {
  const [file, setFile] = useState<File | null>(null);
  const dash = useGenerateDashboard();
  const data = dash.data;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <div className="eyebrow">لمحة تنفيذية</div>
          <h1>مركز الرؤى</h1>
        </div>
        <label className="btn btn-primary">
          <UploadCloud size={16} /> تحميل بيانات
          <input type="file" accept=".csv,.xlsx,.xls" hidden
                 onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); dash.mutate(f); } }} />
        </label>
      </header>

      {dash.isPending && <div className="loading"><Loader2 className="spin" /> جارٍ توليد اللوحة...</div>}
      {dash.isError && <div className="error-box">{(dash.error as any)?.response?.data?.detail ?? "تعذّر توليد اللوحة"}</div>}
      {!file && !data && <div className="empty"><UploadCloud size={38} /><h3>ارفع ملفاً لبناء لوحة التحكم</h3></div>}

      {data && (
        <>
          <section className="kpis">
            {data.kpis.map((k: any, i: number) => (
              <div className="kpi" key={i}>
                <span className="kpi-label">{k.label}</span>
                <span className="kpi-val tnum">
                  {k.format === "currency" ? formatMoney(k.value) : Number(k.value).toLocaleString()}
                </span>
              </div>
            ))}
          </section>
          <section className="charts">
            {data.charts.map((c: any, i: number) => (
              <div className="panel" key={i}>
                <div className="panel-head"><b>{c.title}</b></div>
                <div className="panel-body"><ReactECharts option={toOption(c)} style={{ height: 300 }} /></div>
              </div>
            ))}
          </section>
        </>
      )}
    </div>
  );
}

function formatMoney(v: number) {
  if (v >= 1e6) return (v / 1e6).toFixed(2) + "م";
  if (v >= 1e3) return (v / 1e3).toFixed(1) + "ألف";
  return v.toFixed(0);
}

function toOption(c: any) {
  const base = { grid: { left: 40, right: 20, top: 20, bottom: 40 }, tooltip: { trigger: "axis" } };
  if (c.type === "bar")
    return { ...base, xAxis: { type: "category", data: c.x }, yAxis: { type: "value" },
             series: [{ type: "bar", data: c.y, itemStyle: { color: PRIMARY, borderRadius: [6, 6, 0, 0] } }] };
  if (c.type === "line")
    return { ...base, xAxis: { type: "category", data: c.x }, yAxis: { type: "value" },
             series: [{ type: "line", data: c.y, smooth: true, areaStyle: { opacity: 0.1 }, lineStyle: { color: PRIMARY, width: 2.5 } }] };
  if (c.type === "heatmap")
    return { tooltip: {}, grid: { top: 30, left: 80, bottom: 60 },
             xAxis: { type: "category", data: c.axes }, yAxis: { type: "category", data: c.axes },
             visualMap: { min: -1, max: 1, calculable: true, orient: "horizontal", left: "center", bottom: 0, inRange: { color: [TEAL, "#fff", AMBER] } },
             series: [{ type: "heatmap", data: c.matrix.flatMap((row: number[], i: number) => row.map((v, j) => [j, i, v])) }] };
  return base;
}
```

# src/features/forecasting/Forecasting.tsx + logic/LogicEngine.tsx

### `src/features/forecasting/Forecasting.tsx`
رفع ملف → اختيار عمود الزمن والمستهدف → تشغيل → رسم التنبؤ ونطاق الثقة + النموذج المختار والـ MAPE.

```tsx
import { useState } from "react";
import ReactECharts from "echarts-for-react";
import { Play, Loader2 } from "lucide-react";
import { useRunForecast } from "../../api/hooks";

export default function Forecasting() {
  const [file, setFile] = useState<File | null>(null);
  const [dateCol, setDateCol] = useState("");
  const [targetCol, setTargetCol] = useState("");
  const fc = useRunForecast();
  const r = fc.data;

  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">تنبؤ زمني</div><h1>التنبؤ بالإيرادات</h1></div></header>
      <div className="config">
        <label className="btn btn-ghost">رفع ملف<input type="file" hidden accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} /></label>
        <input placeholder="عمود التاريخ" value={dateCol} onChange={(e) => setDateCol(e.target.value)} />
        <input placeholder="العمود المستهدف" value={targetCol} onChange={(e) => setTargetCol(e.target.value)} />
        <button className="btn btn-primary" disabled={!file || !dateCol || !targetCol || fc.isPending}
                onClick={() => fc.mutate({ file: file!, date_col: dateCol, target_col: targetCol })}>
          {fc.isPending ? <Loader2 className="spin" size={16} /> : <Play size={16} />} تشغيل التنبؤ
        </button>
      </div>
      {fc.isError && <div className="error-box">{(fc.error as any)?.response?.data?.detail ?? "تعذّر التنبؤ"}</div>}
      {r && (
        <div className="grid2">
          <div className="panel"><div className="panel-body"><ReactECharts option={forecastOption(r)} style={{ height: 340 }} /></div></div>
          <div className="col">
            <div className="panel"><div className="panel-body"><span className="signal-label">النموذج المختار</span><div className="signal-val">{r.model_selected} · MAPE {r.mape}%</div></div></div>
            <div className="insight">{r.insight} (النمو: {r.growth_pct}%)</div>
          </div>
        </div>
      )}
    </div>
  );
}

function forecastOption(r: any) {
  const hx = r.history.map((p: any) => p.date), hy = r.history.map((p: any) => p.value);
  const fx = r.forecast.map((p: any) => p.date), fy = r.forecast.map((p: any) => p.value);
  return {
    tooltip: { trigger: "axis" }, grid: { left: 45, right: 20, top: 20, bottom: 40 },
    xAxis: { type: "category", data: [...hx, ...fx] }, yAxis: { type: "value" },
    series: [
      { name: "فعلي", type: "line", data: hy, smooth: true, lineStyle: { color: "#6d28d9", width: 2.5 }, areaStyle: { opacity: 0.08 } },
      { name: "متوقع", type: "line", data: [...hy.map(() => null), ...fy], smooth: true, lineStyle: { color: "#e8a13a", width: 2.5, type: "dashed" } },
    ],
  };
}
```

### `src/features/logic/LogicEngine.tsx`
رفع ملف → فحص المنطق → عرض المخالفات بالخطورة.

```tsx
import { useState } from "react";
import { ScanLine, Loader2, AlertOctagon, AlertTriangle } from "lucide-react";
import { useAuditLogic } from "../../api/hooks";

export default function LogicEngine() {
  const [file, setFile] = useState<File | null>(null);
  const audit = useAuditLogic();
  const r = audit.data;
  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">مدقّق منطق الأعمال</div><h1>مدقّق المنطق</h1></div>
        <label className="btn btn-primary"><ScanLine size={16} /> رفع وفحص
          <input type="file" hidden accept=".csv,.xlsx" onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); audit.mutate(f); } }} /></label>
      </header>
      {audit.isPending && <div className="loading"><Loader2 className="spin" /> جارٍ الفحص...</div>}
      {r && (
        <>
          <div className="kpis">
            <div className="kpi"><span className="kpi-label">قواعد مفحوصة</span><span className="kpi-val">{r.checked}</span></div>
            <div className="kpi"><span className="kpi-label">مخالفات حرجة</span><span className="kpi-val">{r.critical}</span></div>
            <div className="kpi"><span className="kpi-label">تحذيرات</span><span className="kpi-val">{r.warnings}</span></div>
            <div className="kpi"><span className="kpi-label">اجتازت</span><span className="kpi-val">{r.passed}</span></div>
          </div>
          <div className="panel">
            {r.findings.map((f: any, i: number) => (
              <div className="finding" key={i}>
                {f.severity === "critical" ? <AlertOctagon color="#c0392b" /> : <AlertTriangle color="#b7791f" />}
                <div><h4>{f.title}</h4><code>{f.rule}</code> · {f.rows} صف</div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
```

# src/features/ (Semantic, CommandCenter, Research, Settings)

### `src/features/semantic/Semantic.tsx`
رفع ملف → تحليل الأعمدة → عرض المقاييس/المفاهيم مع أزرار تصحيح (تعلّم).

```tsx
import { useState } from "react";
import { ScanSearch, ThumbsUp } from "lucide-react";
import { useAnalyzeSemantic, useLearnSemantic } from "../../api/hooks";

export default function Semantic() {
  const [file, setFile] = useState<File | null>(null);
  const analyze = useAnalyzeSemantic();
  const learn = useLearnSemantic();
  const r = analyze.data;
  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">فهم الأعمال</div><h1>الطبقة الدلالية</h1></div>
        <label className="btn btn-primary"><ScanSearch size={16} /> تحليل
          <input type="file" hidden accept=".csv,.xlsx" onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); analyze.mutate(f); } }} /></label>
      </header>
      {r && (
        <div className="grid2">
          <div className="panel">
            <div className="panel-head"><b>المقاييس المكتشفة</b></div>
            {r.detected_metrics.map((m: any) => (
              <div className="rule" key={m.name}>
                <div><h4>{m.name}</h4><span className="muted">{m.type} · {m.source}</span></div>
                {m.status === "ai_suggested" && (
                  <button className="btn btn-ghost" onClick={() => learn.mutate({ column: m.name, classification: m.type, is_metric: true })}>
                    <ThumbsUp size={14} /> تأكيد
                  </button>
                )}
              </div>
            ))}
          </div>
          <div className="panel">
            <div className="panel-head"><b>المفاهيم</b></div>
            {r.concepts.map((c: any) => (
              <div className="rule" key={c.name}><div><h4>{c.name}</h4><span className="muted">{c.concept}</span></div></div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
```

### `src/features/control/CommandCenter.tsx`
مركز التحكم (مهندس تقني): صحة النظام من /health، القواعد الذهبية، سجل التدقيق.

```tsx
import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";

export default function CommandCenter() {
  const health = useQuery({ queryKey: ["health"], queryFn: () => api.get("/../health").then((r) => r.data), refetchInterval: 15000 });
  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">مهندس النظام</div><h1>مركز التحكم</h1></div></header>
      <div className="kpis">
        <div className="kpi"><span className="kpi-label">حالة النظام</span><span className="kpi-val" style={{ color: health.data?.status === "ok" ? "#16794a" : "#c0392b" }}>{health.data?.status === "ok" ? "تعمل" : "—"}</span></div>
        <div className="kpi"><span className="kpi-label">البيئة</span><span className="kpi-val">{health.data?.env ?? "—"}</span></div>
      </div>
      {/* القواعد الذهبية وسجل التدقيق (يُربطان بـ /audit و golden-rules endpoints) */}
    </div>
  );
}
```

### `src/features/research/Research.tsx`
مختبر الأبحاث: حقل سؤال باللغة الطبيعية (يُربط بـ nl2sql لاحقاً) + استكشاف حر.

```tsx
import { Search } from "lucide-react";
export default function Research() {
  return (
    <div className="page">
      <header className="page-head"><div><h1>مختبر الأبحاث</h1></div></header>
      <div className="panel"><div className="panel-body search-box"><Search size={18} /> اسأل بياناتك: "ما أعلى منطقة نمواً؟"</div></div>
    </div>
  );
}
```

### `src/features/settings/Settings.tsx`
الإعدادات: اللغة (تغيّر i18n فعلياً)، الأمان (إعداد 2FA عبر /auth/2fa/setup → QR).

```tsx
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../../api/client";

export default function Settings() {
  const { i18n } = useTranslation();
  const [qr, setQr] = useState<string | null>(null);
  async function setup2fa() {
    const { data } = await api.post("/auth/2fa/setup");
    setQr(data.provisioning_uri);
  }
  return (
    <div className="page">
      <header className="page-head"><div><h1>الإعدادات</h1></div></header>
      <div className="panel"><div className="panel-body">
        <div className="rule"><div><h4>اللغة</h4></div>
          <select value={i18n.language} onChange={(e) => i18n.changeLanguage(e.target.value)}>
            <option value="ar">العربية</option><option value="en">English</option><option value="fr">Français</option><option value="zh">中文</option>
          </select>
        </div>
        <div className="rule"><div><h4>المصادقة الثنائية (2FA)</h4></div>
          <button className="btn btn-primary" onClick={setup2fa}>تفعيل</button>
        </div>
        {qr && <p className="muted">امسح الرمز في تطبيق المصادقة: <code>{qr}</code></p>}
      </div></div>
    </div>
  );
}
```

# src/main.tsx + src/i18n.ts + src/App.tsx

نقطة التجميع: react-query + react-i18next + اتجاه RTL تلقائي.
### `src/i18n.ts`

```typescript
import i18n from "i18next";
import { initReactI18next } from "react-i18next";

// bundles are lazy-fetched from GET /i18n/{lang}; seed with a minimal fallback
i18n.use(initReactI18next).init({
  lng: "ar", fallbackLng: "en", resources: {}, interpolation: { escapeValue: false },
});

// fetch a language bundle from the backend and register it
export async function loadBundle(lang: string) {
  const res = await fetch(`${import.meta.env.VITE_API_URL}/i18n/${lang}`);
  const data = await res.json();
  i18n.addResourceBundle(lang, "translation", data.strings, true, true);
  document.documentElement.dir = data.dir;   // RTL for ar
  document.documentElement.lang = lang;
}

i18n.on("languageChanged", (lng) => { loadBundle(lng); });
loadBundle("ar");
export default i18n;
```

### `src/App.tsx`

```tsx
import { useEffect } from "react";
import { BrowserRouter } from "react-router-dom";
import { useAuth } from "./store/auth";
import AppRoutes from "./routes";

export default function App() {
  const { accessToken, loadMe, user } = useAuth();
  useEffect(() => { if (accessToken && !user) loadMe(); }, [accessToken, user, loadMe]);
  return <BrowserRouter><AppRoutes /></BrowserRouter>;
}
```

### `src/main.tsx`

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import "./i18n";
import "./index.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </React.StrictMode>
);
```

بكدة دورة الحياة كاملة: دخول → توكن → loadMe → allowed\_pages → توجيه محمي → رفع ملف → تنظيف/تحليل → عرض النتيجة.

# src/features/research/Research.tsx (متصل — nl2sql + EDA) + hooks إضافية

مختبر الأبحاث المتصل: سؤال باللغة الطبيعية (يستدعي /nl-query/ask) + تقرير EDA (/eda/report). **يستبدل النسخة البسيطة.**
### إضافة لـ `src/api/hooks.ts`

```typescript
export function useAskData() {
  return useMutation({
    mutationFn: (p: { file: File; question: string }) => {
      const fd = new FormData();
      fd.append("file", p.file); fd.append("question", p.question);
      return api.post("/nl-query/ask", fd).then((r) => r.data);
    },
  });
}
export function useEdaReport() {
  return useMutation({ mutationFn: (file: File) => {
    const fd = new FormData(); fd.append("file", file);
    return api.post("/eda/report", fd).then((r) => r.data);
  }});
}
```

### `src/features/research/Research.tsx`

```tsx
import { useState } from "react";
import ReactECharts from "echarts-for-react";
import { Search, UploadCloud, Loader2, Sparkles } from "lucide-react";
import { useAskData, useEdaReport } from "../../api/hooks";

export default function Research() {
  const [file, setFile] = useState<File | null>(null);
  const [q, setQ] = useState("");
  const ask = useAskData();
  const eda = useEdaReport();
  const a = ask.data;

  return (
    <div className="page">
      <header className="page-head">
        <div><div className="eyebrow">استكشاف حر · اسأل بياناتك</div><h1>مختبر الأبحاث</h1></div>
        <label className="btn btn-ghost"><UploadCloud size={16} /> {file ? file.name : "رفع ملف"}
          <input type="file" hidden accept=".csv,.xlsx" onChange={(e) => { const f = e.target.files?.[0] ?? null; setFile(f); if (f) eda.mutate(f); }} /></label>
      </header>

      <div className="search-box">
        <Search size={18} />
        <input value={q} onChange={(e) => setQ(e.target.value)}
               placeholder='اسأل بالعربي: "أعلى 5 مناطق في المبيعات؟"'
               onKeyDown={(e) => { if (e.key === "Enter" && file && q) ask.mutate({ file, question: q }); }} />
        <button className="btn btn-primary" disabled={!file || !q || ask.isPending}
                onClick={() => ask.mutate({ file: file!, question: q })}>
          {ask.isPending ? <Loader2 className="spin" size={16} /> : <Sparkles size={16} />} اسأل
        </button>
      </div>

      {!file && <div className="empty"><Search size={38} /><h3>ارفع ملفاً واسأل أي سؤال بالعربي</h3></div>}

      {ask.isError && <div className="error-box">{(ask.error as any)?.response?.data?.detail ?? "تعذّر تنفيذ السؤال"}</div>}
      {a?.error && <div className="error-box">{a.error}</div>}

      {a && !a.error && (
        <div className="panel">
          <div className="panel-head"><b>النتيجة</b> <code className="sql">{a.sql}</code></div>
          <div className="panel-body">
            {a.chart && (
              <ReactECharts style={{ height: 280 }} option={{
                grid: { left: 40, right: 20, top: 20, bottom: 60 }, tooltip: { trigger: "axis" },
                xAxis: { type: "category", data: a.rows.map((r: any) => r[a.chart.x]), axisLabel: { rotate: 30 } },
                yAxis: { type: "value" },
                series: [{ type: "bar", data: a.rows.map((r: any) => Number(r[a.chart.y])), itemStyle: { color: "#6d28d9", borderRadius: [6, 6, 0, 0] } }],
              }} />
            )}
            <div className="tbl-scroll">
              <table>
                <thead><tr>{a.columns.map((c: string) => <th key={c}>{c}</th>)}</tr></thead>
                <tbody>{a.rows.slice(0, 50).map((r: any, i: number) => (
                  <tr key={i}>{a.columns.map((c: string) => <td key={c}>{r[c]}</td>)}</tr>))}</tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {eda.data && (
        <div className="panel">
          <div className="panel-head"><b>تقرير الاستكشاف التلقائي</b> <span>جودة {eda.data.quality_score}%</span></div>
          <div className="panel-body">
            {eda.data.warnings.map((w: string, i: number) => <div className="warn-row" key={i}>{w}</div>)}
          </div>
        </div>
      )}
    </div>
  );
}
```

# hooks إضافية + CommandCenter مُحدَّث (anomaly/automl/monitoring)

ربط الموديولات الجديدة في الفرونت: anomaly + automl (مختبر الأبحاث/المهندس) + مراقبة النظام (مركز التحكم).
### إضافة لـ `src/api/hooks.ts`

```typescript
export function useAnomaly() {
  return useMutation({
    mutationFn: (p: { file: File; contamination?: number; min_agreement?: number }) => {
      const fd = new FormData();
      fd.append("file", p.file);
      fd.append("contamination", String(p.contamination ?? 0.05));
      fd.append("min_agreement", String(p.min_agreement ?? 2));
      return api.post("/ml/anomaly", fd).then((r) => r.data);
    },
  });
}
export function useAutoML() {
  return useMutation({
    mutationFn: (p: { file: File; target: string }) => {
      const fd = new FormData();
      fd.append("file", p.file); fd.append("target", p.target);
      return api.post("/ml/automl", fd).then((r) => r.data);
    },
  });
}
export function useSystemMetrics() {
  return useQuery({ queryKey: ["sys-metrics"], queryFn: () => api.get("/monitoring/metrics").then((r) => r.data), refetchInterval: 5000 });
}
export function useHealthChecks() {
  return useQuery({ queryKey: ["health-checks"], queryFn: () => api.get("/monitoring/health-checks").then((r) => r.data), refetchInterval: 15000 });
}
```

### `src/features/control/CommandCenter.tsx` (مُحدَّث — مراقبة حية)

```tsx
import { useSystemMetrics, useHealthChecks } from "../../api/hooks";

export default function CommandCenter() {
  const metrics = useSystemMetrics();
  const health = useHealthChecks();
  const m = metrics.data;
  const checks = health.data?.checks ?? {};

  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">مهندس النظام</div><h1>مركز التحكم</h1></div></header>
      <div className="kpis">
        <div className="kpi"><span className="kpi-label">CPU</span><span className="kpi-val tnum">{m?.available ? `${m.cpu_percent}%` : "—"}</span></div>
        <div className="kpi"><span className="kpi-label">الذاكرة</span><span className="kpi-val tnum">{m?.available ? `${m.memory.percent}%` : "—"}</span></div>
        <div className="kpi"><span className="kpi-label">القرص</span><span className="kpi-val tnum">{m?.available ? `${m.disk.percent}%` : "—"}</span></div>
        <div className="kpi"><span className="kpi-label">الحالة</span><span className="kpi-val" style={{ color: health.data?.overall_status === "healthy" ? "#16794a" : "#b7791f" }}>{health.data?.overall_status === "healthy" ? "سليم" : "تحت المراقبة"}</span></div>
      </div>
      <div className="panel">
        <div className="panel-head"><b>فحوصات الصحة</b></div>
        <div className="panel-body">
          {Object.entries(checks).map(([k, ok]) => (
            <div className="rule" key={k}>
              <div><h4>{k}</h4></div>
              <span className={ok ? "pill pill-ok" : "pill pill-risk"}>{ok ? "يعمل" : "متوقف"}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
```

ملاحظة: شاشة anomaly/automl تُضاف كتبويبات داخل مختبر الأبحاث (تستخدم useAnomaly / useAutoML وترسم النتيجة بـ ECharts زي باقي الشاشات).