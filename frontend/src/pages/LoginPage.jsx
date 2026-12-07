import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Building2, Loader2 } from "lucide-react";
import useAuth from "../hooks/useAuth.js";
import { errorMessage } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import { homeForRole } from "../routes/roles.js";

// Seeded by `python manage.py seed_demo`; one click fills the form so the demo flow is quick.
const DEMO_PASSWORD = "DemoPass123!";
const DEMO_ACCOUNTS = [
  { label: "Alpha Designer", email: "alpha.designer@example.com" },
  { label: "Alpha Reviewer", email: "alpha.reviewer@example.com" },
  { label: "Alpha Marketing", email: "alpha.marketing@example.com" },
  { label: "Alpha Sales", email: "alpha.sales@example.com" },
  { label: "Beta Reviewer", email: "beta.reviewer@example.com" },
];

export default function LoginPage() {
  const { user, login, sessionMessage } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (user) return <Navigate to={homeForRole(user.role)} replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const loggedIn = await login(email.trim(), password);
      navigate(homeForRole(loggedIn.role), { replace: true });
    } catch (err) {
      setError(err?.response?.status === 401 ? "Invalid email or password." : errorMessage(err));
    } finally { setBusy(false); }
  };

  const fillDemo = (account) => {
    setEmail(account.email);
    setPassword(DEMO_PASSWORD);
    setError("");
  };

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="card w-full max-w-sm p-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-md bg-blue-600 text-white"><Building2 className="h-5 w-5" /></div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Project Change Desk</h1>
            <p className="text-xs text-slate-500">Sign in to your organisation workspace</p>
          </div>
        </div>
        {sessionMessage && <div className="mb-4 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-700">{sessionMessage}</div>}
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label" htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} className="input" />
          </div>
          <div>
            <label className="label" htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} className="input" />
          </div>
          <ErrorMessage message={error} />
          <button type="submit" disabled={busy} className="btn-primary w-full justify-center">
            {busy && <Loader2 className="h-4 w-4 animate-spin" />} {busy ? "Signing in…" : "Log in"}
          </button>
        </form>
        <div className="mt-6 border-t border-slate-200 pt-4">
          <p className="label">Demo accounts</p>
          <div className="flex flex-wrap gap-2">
            {DEMO_ACCOUNTS.map((account) => (
              <button key={account.email} type="button" onClick={() => fillDemo(account)} className="btn-secondary px-2.5 py-1.5 text-xs">
                {account.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
