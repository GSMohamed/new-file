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