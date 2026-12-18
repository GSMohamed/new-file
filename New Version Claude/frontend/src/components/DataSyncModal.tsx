import { X, CloudFog, Database, Link, RefreshCw } from "lucide-react";
import { useState } from "react";

export default function DataSyncModal({ onClose }: { onClose: () => void }) {
  const [syncing, setSyncing] = useState(false);

  const handleSync = () => {
    setSyncing(true);
    setTimeout(() => {
      setSyncing(false);
      onClose();
    }, 2000);
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3>مزامنة البيانات السحابية</h3>
          <button className="btn-close" onClick={onClose}><X size={20} /></button>
        </div>
        <div className="modal-body">
          <div className="sync-sources">
            <label className="sync-card">
              <input type="radio" name="source" defaultChecked />
              <div className="sync-card-content">
                <CloudFog size={24} color="#3b82f6" />
                <span>Google Drive</span>
              </div>
            </label>
            <label className="sync-card">
              <input type="radio" name="source" />
              <div className="sync-card-content">
                <Database size={24} color="#10b981" />
                <span>SQL Server</span>
              </div>
            </label>
            <label className="sync-card">
              <input type="radio" name="source" />
              <div className="sync-card-content">
                <Link size={24} color="#f59e0b" />
                <span>Web URL</span>
              </div>
            </label>
          </div>
          
          <div className="sync-settings">
            <label>رابط المصدر:</label>
            <input type="text" placeholder="https://..." className="form-input" />
            
            <label>جدولة المزامنة:</label>
            <select className="form-input">
              <option>يدوي (الآن فقط)</option>
              <option>كل 5 دقائق</option>
              <option>كل ساعة</option>
              <option>يومياً</option>
            </select>
          </div>
        </div>
        <div className="modal-footer">
          <button className="btn btn-secondary" onClick={onClose}>إلغاء</button>
          <button className="btn btn-primary" onClick={handleSync} disabled={syncing}>
            {syncing ? <RefreshCw className="spin" size={16} /> : <RefreshCw size={16} />}
            بدء المزامنة
          </button>
        </div>
      </div>
    </div>
  );
}
