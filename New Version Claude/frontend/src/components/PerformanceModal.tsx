import { X, Activity, Zap, Cpu, HardDrive } from "lucide-react";

export default function PerformanceModal({ onClose }: { onClose: () => void }) {
  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3>مركز الأداء والموارد</h3>
          <button className="btn-close" onClick={onClose}><X size={20} /></button>
        </div>
        <div className="modal-body">
          <div className="perf-stats">
            <div className="perf-stat">
              <Cpu size={24} color="#8b5cf6" />
              <div className="perf-stat-text">
                <span className="perf-stat-val">32%</span>
                <span className="perf-stat-lbl">استهلاك المعالج</span>
              </div>
            </div>
            <div className="perf-stat">
              <HardDrive size={24} color="#10b981" />
              <div className="perf-stat-text">
                <span className="perf-stat-val">1.2 GB</span>
                <span className="perf-stat-lbl">استهلاك الذاكرة (RAM)</span>
              </div>
            </div>
            <div className="perf-stat">
              <Activity size={24} color="#ef4444" />
              <div className="perf-stat-text">
                <span className="perf-stat-val">Large</span>
                <span className="perf-stat-lbl">حجم البيانات الحالي</span>
              </div>
            </div>
          </div>
          
          <div className="perf-actions">
            <h4>تحسين البيانات الضخمة (Pre-aggregation)</h4>
            <p>يساعد التجميع المسبق في تسريع الواجهة وتقليل الحمل عند التعامل مع بيانات تفوق 100 ألف صف.</p>
            <button className="btn btn-primary" style={{ width: '100%', marginTop: '10px' }}>
              <Zap size={16} /> بناء المجمع (Build Extract)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
