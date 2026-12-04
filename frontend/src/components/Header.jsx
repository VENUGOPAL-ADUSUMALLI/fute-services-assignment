import { Bell } from "lucide-react";
import useAuth from "../hooks/useAuth.js";

export default function Header({ title, subtitle, badgeCount = 0, badgeLabel = "unread alerts", actions }) {
  const { user } = useAuth();
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
        {subtitle && <p className="mt-0.5 text-sm text-slate-500">{subtitle}</p>}
      </div>
      <div className="flex items-center gap-3">
        {actions}
        <div className="relative flex items-center gap-2 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-600" title={`${badgeCount} ${badgeLabel}`}>
          <Bell className="h-4 w-4" />
          {badgeCount > 0 && <span className="absolute -right-1.5 -top-1.5 rounded-full bg-red-500 px-1.5 text-[10px] font-bold text-white">{badgeCount}</span>}
          <span className="hidden sm:inline">{user.full_name}</span>
          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-500">{user.role}</span>
        </div>
      </div>
    </header>
  );
}
