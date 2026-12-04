import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "../components/Layout.jsx";
import LoginPage from "../pages/LoginPage.jsx";
import DesignerDashboard from "../pages/DesignerDashboard.jsx";
import ProjectDetailPage from "../pages/ProjectDetailPage.jsx";
import ComparisonDetailPage from "../pages/ComparisonDetailPage.jsx";
import ReviewerDashboard from "../pages/ReviewerDashboard.jsx";
import DepartmentDashboard from "../pages/DepartmentDashboard.jsx";
import NotFoundPage from "../pages/NotFoundPage.jsx";
import ProtectedRoute from "./ProtectedRoute.jsx";
import useAuth from "../hooks/useAuth.js";
import { homeForRole } from "./roles.js";

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  return <Navigate to={user ? homeForRole(user.role) : "/login"} replace />;
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<HomeRedirect />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route element={<ProtectedRoute roles={["DESIGNER"]} />}>
            <Route path="/designer" element={<DesignerDashboard />} />
          </Route>
          <Route element={<ProtectedRoute roles={["DESIGNER", "REVIEWER"]} />}>
            <Route path="/projects/:projectId" element={<ProjectDetailPage />} />
            <Route path="/comparisons/:comparisonId" element={<ComparisonDetailPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={["REVIEWER"]} />}>
            <Route path="/review" element={<ReviewerDashboard />} />
          </Route>
          <Route element={<ProtectedRoute roles={["MARKETING", "SALES"]} />}>
            <Route path="/feed" element={<DepartmentDashboard />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
