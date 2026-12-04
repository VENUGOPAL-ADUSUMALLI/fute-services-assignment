import { NavLink } from "react-router-dom";
import { Bell, CheckSquare, FolderKanban, LayoutDashboard, LogOut, Rss } from "lucide-react";
import useAuth from "../hooks/useAuth.js";

const NAV = {
  DESIGNER: [{ to: "/designer", label: "Projects", icon: FolderKanban }],
  REVIEWER: [{ to: "/review", label: "Review queue", icon: CheckSquare }],
  MARKETING: [{ to: "/feed", label: "Approved changes & alerts", icon: Rss }],
  SALES: [{ to: "/feed", label: "Approved changes & alerts", icon: Rss }],
};

export default function Sidebar({ badgeCount = 0 }) {
  const { user, logout } = useAuth();
  const org = user.organisation;
  const items = NAV[user.role] || [];
  return (
    <aside className="flex w-full flex-row items-center justify-between bg-slate-900 px-4 py-3 text-slate-200 md:min-h-screen md:w-60 md:flex-col md:items-stretch md:justify-start md:px-4 md:py-5">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-md text-sm font-bold text-white" style={{ backgroundColor: org.primary_colour }}>
          {org.logo_initials}
        </div>
        <div className="leading-tight">
          <div className="text-sm font-semibold text-white">{org.name}</div>
          <div className="text-[11px] text-slate-400">Project Change Desk</div>
        </div>
      </div>

      <nav className="hidden md:mt-8 md:flex md:flex-col md:gap-1">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} className={({ isActive }) =>
            `flex items-center gap-2 rounded-md px-3 py-2 text-sm ${isActive ? "bg-slate-800 text-white" : "text-slate-300 hover:bg-slate-800 hover:text-white"}`}>
            <Icon className="h-4 w-4" /> {label}
            {badgeCount > 0 && <span className="ml-auto rounded-full bg-blue-600 px-2 text-[11px] font-semibold text-white">{badgeCount}</span>}
          </NavLink>
        ))}
      </nav>

      <div className="flex items-center gap-3 md:mt-auto md:flex-col md:items-stretch md:border-t md:border-slate-800 md:pt-4">
        <div className="hidden md:block">
          <div className="text-sm text-white">{user.full_name}</div>
          <div className="text-[11px] uppercase tracking-wide text-slate-400">{user.role}</div>
        </div>
        <button onClick={() => logout()} className="flex items-center gap-2 rounded-md px-3 py-2 text-sm text-slate-300 hover:bg-slate-800 hover:text-white">
          <LogOut className="h-4 w-4" /> <span className="hidden md:inline">Logout</span>
        </button>
      </div>
    </aside>
  );
}

export { LayoutDashboard, Bell };
