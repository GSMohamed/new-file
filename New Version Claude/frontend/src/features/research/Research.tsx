import { useState } from "react";
import ReactECharts from "echarts-for-react";
import { Search, UploadCloud, Loader2, Sparkles, Activity } from "lucide-react";
import { useAskData, useRunResearch } from "../../api/hooks";

export default function Research() {
  const [file, setFile] = useState<File | null>(null);
  const [q, setQ] = useState("");
  const ask = useAskData();
  const research = useRunResearch();
  const a = ask.data;
  const resData = research.data;

  return (
    <div className="page">
      <header className="page-head">
        <div><div className="eyebrow">استكشاف حر · اسأل بياناتك</div><h1>مختبر الأبحاث</h1></div>
        <label className="btn btn-ghost"><UploadCloud size={16} /> {file ? file.name : "رفع ملف"}
          <input type="file" hidden accept=".csv,.xlsx" onChange={(e) => { const f = e.target.files?.[0] ?? null; setFile(f); }} /></label>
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
      
      <div className="config" style={{marginTop: "16px"}}>
        <button className="btn btn-secondary" disabled={!file || research.isPending} onClick={() => research.mutate({ file: file!, tool_name: "pca" })}>تحليل المكونات (PCA)</button>
        <button className="btn btn-secondary" disabled={!file || research.isPending} onClick={() => research.mutate({ file: file!, tool_name: "kmeans" })}>تجميع (K-Means)</button>
        <button className="btn btn-secondary" disabled={!file || research.isPending} onClick={() => research.mutate({ file: file!, tool_name: "anomaly" })}>عزل الشذوذ (Anomaly)</button>
      </div>

      {!file && <div className="empty"><Search size={38} /><h3>ارفع ملفاً واستخدم أدوات التحليل المتقدمة</h3></div>}

      {research.isPending && <div className="loading" style={{marginTop: "20px"}}><Loader2 className="spin" /> جارٍ التحليل...</div>}

      {resData && !research.isPending && (
        <div className="panel" style={{marginTop: "20px"}}>
          <div className="panel-head"><b>نتائج التحليل المتقدم</b></div>
          <div className="panel-body">
            {resData.error ? <div className="error-box">{resData.error}</div> : (
              <div className="insight">
                {resData.explained_variance && <div><b>مكونات PCA (تباين مفسر):</b> {resData.explained_variance.map((v:number)=>v.toFixed(3)).join(" ، ")}</div>}
                {resData.cluster_centers && <div><b>مراكز K-Means:</b> تم إيجاد {resData.cluster_centers.length} تجمعات.</div>}
                {resData.anomaly_count !== undefined && <div><b>الشذوذ المكتشف:</b> {resData.anomaly_count} من أصل {resData.total_rows} صفاً.</div>}
              </div>
            )}
          </div>
        </div>
      )}

      {a && !a.error && (
        <div className="panel" style={{marginTop: "20px"}}>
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
    </div>
  );
}