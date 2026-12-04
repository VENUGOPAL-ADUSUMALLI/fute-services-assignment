import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar.jsx";
import useAuth from "../hooks/useAuth.js";
import useApi from "../hooks/useApi.js";
import { alertsApi, changesApi } from "../api/endpoints.js";

/** Shared dashboard shell. The sidebar badge shows unread alerts (Marketing/Sales) or pending changes (Reviewer). */
export default function Layout() {
  const { user } = useAuth();
  const isDepartment = ["MARKETING", "SALES"].includes(user.role);
  const { data } = useApi(
    () => (isDepartment ? alertsApi.list() : user.role === "REVIEWER" ? changesApi.list({ status: "PENDING" }) : Promise.resolve(null)),
    [user.role]
  );
  const badgeCount = isDepartment ? data?.unread_count || 0 : data?.counts?.pending || 0;
  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <Sidebar badgeCount={badgeCount} />
      <main className="flex-1 px-4 py-6 md:px-8">
        <div className="mx-auto max-w-6xl">
          <Outlet context={{ badgeCount }} />
        </div>
      </main>
    </div>
  );
}
