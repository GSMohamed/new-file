import { useState } from "react";
import ReactECharts from "echarts-for-react";
import { Play, Loader2 } from "lucide-react";
import { useRunForecast } from "../../api/hooks";

export default function Forecasting() {
  const [file, setFile] = useState<File | null>(null);
  const [dateCol, setDateCol] = useState("");
  const [targetCol, setTargetCol] = useState("");
  const [modelType, setModelType] = useState("auto");
  const fc = useRunForecast();
  const r = fc.data;

  return (
    <div className="page">
      <header className="page-head"><div><div className="eyebrow">تنبؤ زمني</div><h1>التنبؤ بالإيرادات</h1></div></header>
      <div className="config">
        <label className="btn btn-ghost">رفع ملف<input type="file" hidden accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} /></label>
        <input placeholder="عمود التاريخ" value={dateCol} onChange={(e) => setDateCol(e.target.value)} />
        <input placeholder="العمود المستهدف" value={targetCol} onChange={(e) => setTargetCol(e.target.value)} />
        <select className="form-input" value={modelType} onChange={(e) => setModelType(e.target.value)}>
          <option value="auto">تلقائي</option>
          <option value="linear">خطي (Linear)</option>
          <option value="polynomial">حدودي (Polynomial)</option>
          <option value="seasonal">موسمي (Seasonal)</option>
          <option value="tirex">متقدم (TiRex xLSTM)</option>
        </select>
        <button className="btn btn-primary" disabled={!file || !dateCol || !targetCol || fc.isPending}
                onClick={() => fc.mutate({ file: file!, date_col: dateCol, target_col: targetCol, model_type: modelType })}>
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
  
  // Extract anomalies
  const anomalyData = r.history.map((p: any) => p.is_anomaly ? p.value : null);

  return {
    tooltip: { trigger: "axis" }, grid: { left: 55, right: 20, top: 20, bottom: 40 },
    xAxis: { type: "category", data: [...hx, ...fx] }, yAxis: { type: "value" },
    series: [
      { name: "فعلي", type: "line", data: hy, smooth: true, lineStyle: { color: "#6d28d9", width: 2.5 }, areaStyle: { opacity: 0.08 } },
      { name: "شذوذ (Anomaly)", type: "scatter", data: anomalyData, itemStyle: { color: "#e74c3c" }, symbolSize: 10, zlevel: 2 },
      { name: "متوقع", type: "line", data: [...hy.map(() => null), ...fy], smooth: true, lineStyle: { color: "#e8a13a", width: 2.5, type: "dashed" } },
    ],
  };
}