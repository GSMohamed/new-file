import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Mail, Lock, ArrowLeft, ShieldAlert } from "lucide-react";
import { useAuth } from "../store/auth";
import "./login.css";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [need2fa, setNeed2fa] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null); setLoading(true);
    try {
      await login(email, password, need2fa ? totp : undefined);
      const first = useAuth.getState().user!.allowed_pages[0];
      navigate(`/${first}`);
    } catch (err: any) {
      const detail = err?.response?.data?.detail ?? "تعذّر تسجيل الدخول";
      if (String(detail).toLowerCase().includes("two-factor")) { setNeed2fa(true); setError("أدخل رمز المصادقة الثنائية"); }
      else setError(detail);
    } finally { setLoading(false); }
  }

  return (
    <div className="login">
      <aside className="brand-side">{/* نفس هيرو البراند من التصميم */}</aside>
      <main className="form-side">
        <form className="card" onSubmit={submit}>
          <h2>تسجيل الدخول</h2>
          <p className="sub">أدخل بياناتك للوصول إلى مساحة العمل</p>

          <label>البريد الإلكتروني</label>
          <div className="input-wrap">
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            <Mail size={18} />
          </div>

          <label>كلمة المرور</label>
          <div className="input-wrap">
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            <Lock size={18} />
          </div>

          {need2fa && (
            <>
              <label>رمز المصادقة الثنائية</label>
              <div className="input-wrap">
                <input inputMode="numeric" value={totp} onChange={(e) => setTotp(e.target.value)} placeholder="123456" />
              </div>
            </>
          )}

          {error && <div className="lock-note"><ShieldAlert size={18} /><span>{error}</span></div>}

          <button className="btn-login" disabled={loading}>
            {loading ? "جارٍ الدخول..." : "دخول المنصة"} <ArrowLeft size={18} />
          </button>
        </form>
      </main>
    </div>
  );
}