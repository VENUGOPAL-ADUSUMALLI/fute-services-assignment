import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Building2, Loader2 } from "lucide-react";
import useAuth from "../hooks/useAuth.js";
import { errorMessage } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import { homeForRole } from "../routes/roles.js";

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
      </div>
    </div>
  );
}
