import { useState } from "react";
import { UploadCloud, Sparkles, ScrollText, Loader2 } from "lucide-react";
import { useRunCleaning } from "../../api/hooks";
import "./lab.css";

export default function DataLab() {
  const [file, setFile] = useState<File | null>(null);
  const [strategy, setStrategy] = useState("smart_auto");
  const [knnK, setKnnK] = useState(5);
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
          <div className="upload-info">
            <span>{file.name} · {(file.size / 1024 / 1024).toFixed(1)} م.ب</span>
            <div className="strategy-controls">
              <select 
                className="form-input" 
                value={strategy} 
                onChange={(e) => setStrategy(e.target.value)}
              >
                <option value="smart_auto">Smart Auto</option>
                <option value="mean_median">Mean / Median</option>
                <option value="knn">KNN Imputer</option>
                <option value="iterative">Iterative Imputer</option>
                <option value="random_forest">Random Forest</option>
                <option value="vae">Deep Generative (VAE)</option>
                <option value="misgan">MISGAN</option>
              </select>
              {strategy === 'knn' && (
                <input 
                  type="number" 
                  min="2" max="20" 
                  className="form-input" 
                  style={{width: '70px'}} 
                  value={knnK} 
                  onChange={(e) => setKnnK(Number(e.target.value))} 
                  title="KNN Neighbors"
                />
              )}
            </div>
          </div>
          <button className="btn btn-primary" disabled={cleaning.isPending}
                  onClick={() => cleaning.mutate({ 
                    file, 
                    iterative_imputation: true, 
                    imputation_strategy: strategy, 
                    knn_k: knnK 
                  })}>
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