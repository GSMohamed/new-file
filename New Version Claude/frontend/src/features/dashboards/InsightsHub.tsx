import { useState } from "react";
import ReactECharts from "echarts-for-react";
import { UploadCloud, Loader2 } from "lucide-react";
import { useGenerateDashboard } from "../../api/hooks";

const PRIMARY = "#6d28d9", TEAL = "#0e9aa7", AMBER = "#e8a13a";

export default function InsightsHub() {
  const [file, setFile] = useState<File | null>(null);
  const [persona, setPersona] = useState<string>("manager");
  const dash = useGenerateDashboard();
  const data = dash.data;

  const exportPdf = async () => {
    if (!data) return;
    try {
      const { api } = await import("../../api/client");
      const res = await api.post("/dashboards/export-pdf", {
        title: `تقرير ${persona === 'manager' ? 'الإدارة' : persona === 'analyst' ? 'التحليل' : 'التشغيل'}`,
        summary: data.insights?.join(" ") || "",
        kpis: data.kpis || [],
        insights: data.insights || []
      }, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "report.pdf");
      document.body.appendChild(link);
      link.click();
      link.parentNode?.removeChild(link);
    } catch (e) {
      console.error("PDF Export failed", e);
    }
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <div className="eyebrow">لمحة تنفيذية</div>
          <h1>مركز الرؤى ({persona})</h1>
        </div>
        <div style={{display: 'flex', gap: '8px'}}>
          <select 
            className="form-input" 
            value={persona} 
            onChange={(e) => { 
                setPersona(e.target.value); 
                if (file) { dash.mutate({ file: file, persona: e.target.value }); } 
            }}
          >
            <option value="manager">المدير (Manager)</option>
            <option value="analyst">المحلل (Analyst)</option>
            <option value="employee">الموظف (Employee)</option>
          </select>
          {data && (
            <button className="btn btn-secondary" onClick={() => exportPdf()}>
              تصدير PDF
            </button>
          )}
          <label className="btn btn-primary">
            <UploadCloud size={16} /> تحميل بيانات
            <input type="file" accept=".csv,.xlsx,.xls" hidden
                   onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); dash.mutate({ file: f, persona }); } }} />
          </label>
        </div>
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