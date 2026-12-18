import { useEffect, useState } from "react";
import { useSystemMetrics, useHealthChecks, useCostManagement, useOperationsDashboard, useRlsAudit } from "../../api/hooks";

export default function CommandCenter() {
  const metrics = useSystemMetrics();
  const health = useHealthChecks();
  const cost = useCostManagement();
  const ops = useOperationsDashboard();
  const rls = useRlsAudit();
  
  const [streamData, setStreamData] = useState<any[]>([]);

  useEffect(() => {
    const sse = new EventSource("http://localhost:8000/api/v1/command/stream");
    sse.onmessage = (e) => {
      setStreamData(prev => [...prev.slice(-4), JSON.parse(e.data)]);
    };
    return () => sse.close();
  }, []);

  const m = metrics.data;
  const c = cost.data;
  const o = ops.data;
  const checks = health.data?.checks ?? {};

  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">مهندس النظام</div><h1>مركز التحكم والعمليات</h1></div></header>
      
      <div className="kpis">
        <div className="kpi"><span className="kpi-label">المستخدمين النشطين</span><span className="kpi-val tnum">{o?.active_users ?? "—"}</span></div>
        <div className="kpi"><span className="kpi-label">التكلفة الشهرية</span><span className="kpi-val tnum">${c?.monthly_spend ?? "—"}</span></div>
        <div className="kpi"><span className="kpi-label">الميزانية</span><span className="kpi-val tnum">${c?.budget ?? "—"}</span></div>
        <div className="kpi"><span className="kpi-label">الحالة</span><span className="kpi-val" style={{ color: health.data?.overall_status === "healthy" ? "#16794a" : "#b7791f" }}>{health.data?.overall_status === "healthy" ? "سليم" : "تحت المراقبة"}</span></div>
      </div>

      <div className="grid2">
        <div className="panel">
          <div className="panel-head"><b>تدفق البيانات اللحظي</b></div>
          <div className="panel-body">
            {streamData.length === 0 ? "بانتظار البيانات اللحظية..." : (
               <div className="tbl-scroll">
                  <table>
                    <thead><tr><th>الحدث</th><th>المقياس</th></tr></thead>
                    <tbody>
                      {streamData.map((d, i) => <tr key={i}><td>{d.event_id}</td><td>{d.metric}</td></tr>)}
                    </tbody>
                  </table>
               </div>
            )}
          </div>
        </div>

        <div className="panel">
          <div className="panel-head"><b>فحوصات الصحة وموارد النظام</b></div>
          <div className="panel-body">
            <div className="kpis" style={{marginBottom: "16px"}}>
              <div className="kpi"><span className="kpi-label">CPU</span><span className="kpi-val tnum">{o?.cpu_usage ?? "—"}%</span></div>
              <div className="kpi"><span className="kpi-label">RAM</span><span className="kpi-val tnum">{o?.memory_usage ?? "—"}%</span></div>
            </div>
            {Object.entries(checks).map(([k, ok]) => (
              <div className="rule" key={k}>
                <div><h4>{k}</h4></div>
                <span className={ok ? "pill pill-ok" : "pill pill-risk"}>{ok ? "يعمل" : "متوقف"}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
      
      <div className="panel" style={{marginTop: "20px"}}>
        <div className="panel-head"><b>أمان البيانات (RLS) - المراجعة</b></div>
        <div className="panel-body">
          <button className="btn btn-secondary" onClick={() => rls.mutate()}>تحديث سجل المراجعة</button>
          {rls.data?.audit_logs && (
             <div className="tbl-scroll" style={{marginTop: "12px"}}>
              <table>
                <thead><tr><th>المستخدم</th><th>العملية</th><th>مجموعة البيانات</th><th>النجاح</th></tr></thead>
                <tbody>
                  {rls.data.audit_logs.map((log: any, i: number) => (
                    <tr key={i}>
                      <td>{log.user_id}</td><td>{log.action}</td><td>{log.dataset}</td>
                      <td><span className={log.success ? "pill pill-ok" : "pill pill-risk"}>{log.success ? "نجح" : "فشل"}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
             </div>
          )}
        </div>
      </div>
    </div>
  );
}