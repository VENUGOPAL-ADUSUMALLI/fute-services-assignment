import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-2">
      <p className="text-2xl font-semibold text-slate-800">404</p>
      <p className="text-sm text-slate-500">That page does not exist.</p>
      <Link to="/" className="btn-secondary mt-2">Go home</Link>
    </div>
  );
}
