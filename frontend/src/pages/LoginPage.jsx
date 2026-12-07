import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Bell, Building2, CheckSquare, GitCompare, Loader2, ShieldCheck, Upload } from "lucide-react";
import useAuth from "../hooks/useAuth.js";
import { errorMessage } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import { homeForRole } from "../routes/roles.js";

// Seeded by `python manage.py seed_demo`; one click fills the form so the demo flow is quick.
const DEMO_PASSWORD = "DemoPass123!";
const DEMO_ACCOUNTS = [
  { label: "Alpha Designer", email: "alpha.designer@example.com", role: "Designer", hint: "Uploads briefs and runs comparisons" },
  { label: "Alpha Reviewer", email: "alpha.reviewer@example.com", role: "Reviewer", hint: "Approves or rejects each change" },
  { label: "Alpha Marketing", email: "alpha.marketing@example.com", role: "Marketing", hint: "Sees approved changes only" },
  { label: "Alpha Sales", email: "alpha.sales@example.com", role: "Sales", hint: "Sees approved changes only" },
  { label: "Beta Reviewer", email: "beta.reviewer@example.com", role: "Reviewer", hint: "A different organisation: Alpha's data is invisible" },
];

const ROLE_STYLE = {
  Designer: "bg-blue-50 text-blue-700 ring-blue-200",
  Reviewer: "bg-violet-50 text-violet-700 ring-violet-200",
  Marketing: "bg-amber-50 text-amber-700 ring-amber-200",
  Sales: "bg-emerald-50 text-emerald-700 ring-emerald-200",
};

const STEPS = [
  { icon: Upload, title: "Upload", text: "A designer uploads the next version of a project brief (TXT or PDF)." },
  { icon: GitCompare, title: "Compare", text: "AI lists every difference from the previous version and quotes the evidence." },
  { icon: CheckSquare, title: "Review", text: "A reviewer approves or rejects each change with a comment." },
  { icon: Bell, title: "Notify", text: "Marketing and Sales are alerted about approved changes only." },
];

/** Left half on large screens: what the product does, with a real change from the sample briefs. */
function ProductPanel() {
  return (
    <section className="relative hidden overflow-hidden bg-slate-900 text-slate-300 lg:flex lg:w-1/2 lg:flex-col lg:justify-between lg:p-12">
      <div className="pointer-events-none absolute -left-24 -top-24 h-80 w-80 rounded-full bg-blue-600/30 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 -right-16 h-80 w-80 rounded-full bg-teal-500/20 blur-3xl" />

      <div className="relative flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-md bg-blue-600 text-white"><Building2 className="h-5 w-5" /></div>
        <div className="leading-tight">
          <div className="text-sm font-semibold text-white">Project Change Desk</div>
          <div className="text-[11px] uppercase tracking-wide text-slate-400">Brief version control for property teams</div>
        </div>
      </div>

      <div className="relative max-w-xl">
        <h1 className="text-4xl font-semibold leading-tight tracking-tight text-white">
          Every change between brief versions, <span className="text-blue-300">found, verified and approved</span> before the wider team hears about it.
        </h1>

        <ol className="mt-10 grid gap-6 sm:grid-cols-2">
          {STEPS.map((step, index) => {
            const Icon = step.icon;
            return (
              <li key={step.title} className="flex gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-white/10 ring-1 ring-white/15">
                  <Icon className="h-4 w-4 text-blue-300" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-white"><span className="mr-1.5 font-mono text-xs text-slate-500">0{index + 1}</span>{step.title}</div>
                  <p className="mt-0.5 text-sm text-slate-400">{step.text}</p>
                </div>
              </li>
            );
          })}
        </ol>

        <div className="mt-10 rounded-lg border border-white/10 bg-white/5 p-4">
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-slate-300">Project A: Cedar Heights · v1 → v2</span>
            <span className="rounded-full bg-amber-400/15 px-2 py-0.5 font-semibold text-amber-300">PENDING</span>
          </div>
          <div className="mt-3 text-sm text-white">
            Clubhouse area <span className="text-slate-500 line-through">1,200 sqm</span> → <span className="font-semibold">1,350 sqm</span>
          </div>
          <p className="mt-1 text-xs text-slate-400">Evidence: “Clubhouse area: 1,350 sqm.” · Affects Marketing, Sales</p>
        </div>
      </div>

      <p className="relative flex items-center gap-2 text-xs text-slate-500">
        <ShieldCheck className="h-4 w-4 text-teal-400" /> Alpha and Beta share one codebase and one database and never see each other's data.
      </p>
    </section>
  );
}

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
    <div className="flex min-h-screen bg-white">
      <ProductPanel />

      <section className="flex flex-1 items-center justify-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-blue-600 text-white"><Building2 className="h-5 w-5" /></div>
            <div className="leading-tight">
              <div className="text-sm font-semibold text-slate-900">Project Change Desk</div>
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Brief version control for property teams</div>
            </div>
          </div>

          <h2 className="text-2xl font-semibold tracking-tight text-slate-900">Sign in</h2>
          <p className="mt-1 text-sm text-slate-500">Use your organisation account. You will land on the dashboard for your role.</p>

          {sessionMessage && <div className="mt-6 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-700">{sessionMessage}</div>}

          <form onSubmit={submit} className="mt-6 space-y-4">
            <div>
              <label className="label" htmlFor="email">Email</label>
              <input id="email" type="email" autoComplete="username" autoFocus required value={email} onChange={(e) => setEmail(e.target.value)} className="input" placeholder="you@organisation.com" />
            </div>
            <div>
              <label className="label" htmlFor="password">Password</label>
              <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} className="input" placeholder="••••••••" />
            </div>
            <ErrorMessage message={error} />
            <button type="submit" disabled={busy} className="btn-primary w-full justify-center py-2.5">
              {busy && <Loader2 className="h-4 w-4 animate-spin" />} {busy ? "Signing in…" : "Log in"}
            </button>
          </form>

          <div className="mt-8">
            <div className="flex items-center gap-3 text-[11px] font-medium uppercase tracking-wide text-slate-400">
              <span className="h-px flex-1 bg-slate-200" /> Demo accounts <span className="h-px flex-1 bg-slate-200" />
            </div>
            <div className="mt-4 space-y-2">
              {DEMO_ACCOUNTS.map((account) => {
                const selected = email === account.email;
                return (
                  <button key={account.email} type="button" onClick={() => fillDemo(account)}
                          className={`flex w-full items-center justify-between gap-3 rounded-md border px-3 py-2 text-left transition ${
                            selected ? "border-blue-500 bg-blue-50/60 ring-2 ring-blue-100" : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"}`}>
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-slate-800">{account.label}</div>
                      <div className="truncate text-[11px] text-slate-500">{account.hint}</div>
                    </div>
                    <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ring-1 ${ROLE_STYLE[account.role]}`}>{account.role}</span>
                  </button>
                );
              })}
            </div>
            <p className="mt-3 text-xs text-slate-400">Selecting an account fills in its email and the shared demo password.</p>
          </div>
        </div>
      </section>
    </div>
  );
}
