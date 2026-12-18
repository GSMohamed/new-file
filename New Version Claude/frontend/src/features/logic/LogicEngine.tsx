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
            <div className="panel-head"><b>المخالفات المنطقية</b></div>
            {r.findings.length === 0 ? <p className="muted">لم يتم العثور على مخالفات.</p> : r.findings.map((f: any, i: number) => (
              <div className="finding" key={i}>
                {f.severity === "critical" ? <AlertOctagon color="#c0392b" /> : <AlertTriangle color="#b7791f" />}
                <div><h4>{f.title}</h4><code>{f.rule}</code> · {f.rows} صف</div>
              </div>
            ))}
          </div>

          <div className="grid2" style={{marginTop: "20px"}}>
            <div className="col">
              <div className="panel">
                <div className="panel-head"><b>أقوى الارتباطات الإحصائية</b></div>
                <div className="log">
                  {r.correlations?.map((c: any, i: number) => (
                    <div className="log-item" key={i}>
                      <div className="log-title">{c[0]} ↔ {c[1]}</div>
                      <div className="log-desc">معامل الارتباط: {c[2]}</div>
                    </div>
                  ))}
                  {(!r.correlations || r.correlations.length === 0) && <p className="muted">لا توجد ارتباطات قوية.</p>}
                </div>
              </div>
            </div>
            <div className="col">
              <div className="panel">
                <div className="panel-head"><b>مخطط ذكاء الأعمال المولد (Blueprint)</b></div>
                <div className="insight">
                  <b>النطاق المكتشف:</b> {r.blueprint?.domain}<br/><br/>
                  <b>مؤشرات الأداء (KPIs):</b>
                  <ul>
                    {r.blueprint?.manager_view?.kpis?.map((kpi: any, idx: number) => (
                      <li key={idx}><b>{kpi.name}</b>: {kpi.lineage}</li>
                    ))}
                  </ul>
                  <b>الرسوم المقترحة:</b>
                  <ul>
                    {r.blueprint?.analyst_view?.visuals?.map((vis: any, idx: number) => (
                      <li key={idx}><b>{vis.title}</b> ({vis.type}): {vis.insight}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}