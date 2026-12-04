import { Navigate, Outlet } from "react-router-dom";
import useAuth from "../hooks/useAuth.js";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import { homeForRole } from "./roles.js";

/** Frontend convenience only. Every endpoint re-checks role and organisation on the server. */
export default function ProtectedRoute({ roles }) {
  const { user, loading } = useAuth();
  if (loading) return <LoadingIndicator fullScreen />;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to={homeForRole(user.role)} replace />;
  return <Outlet />;
}
