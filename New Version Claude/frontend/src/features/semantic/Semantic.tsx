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