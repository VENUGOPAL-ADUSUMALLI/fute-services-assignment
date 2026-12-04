import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, RefreshCw } from "lucide-react";
import Header from "../components/Header.jsx";
import LoadingIndicator from "../components/LoadingIndicator.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import EmptyState from "../components/EmptyState.jsx";
import StatusBadge, { Tag } from "../components/StatusBadge.jsx";
import ChangeDetails from "../components/ChangeDetails.jsx";
import useApi from "../hooks/useApi.js";
import useAuth from "../hooks/useAuth.js";
import { comparisonsApi } from "../api/endpoints.js";
import { errorMessage } from "../api/client.js";

export default function ComparisonDetailPage() {
  const { comparisonId } = useParams();
  const { user } = useAuth();
  const { data: cmp, loading, error, reload, setData } = useApi(() => comparisonsApi.get(comparisonId), [comparisonId]);
  const [retrying, setRetrying] = useState(false);
  const [retryError, setRetryError] = useState("");

  if (loading) return <LoadingIndicator />;
  if (error) return <ErrorMessage message={error} onRetry={reload} />;

  const retry = async () => {
    setRetrying(true); setRetryError("");
    try { setData(await comparisonsApi.retry(cmp.id)); }
    catch (err) { setRetryError(errorMessage(err)); }
    finally { setRetrying(false); }
  };

  return (
    <>
      <Header title={`Comparison #${cmp.id}`} subtitle={`v${cmp.old_version} → v${cmp.new_version} · run by ${cmp.created_by_name} · ${new Date(cmp.created_at).toLocaleString()}`}
              actions={<Link to={`/projects/${cmp.project}`} className="btn-secondary"><ArrowLeft className="h-4 w-4" /> Project</Link>} />

      <div className="card mb-6 p-5">
        <div className="flex flex-wrap items-center gap-3">
          <StatusBadge status={cmp.status} />
          {cmp.is_mock && <Tag tone="amber">MOCK MODE – not a real OpenAI result</Tag>}
          <span className="text-sm text-slate-500">Model: {cmp.model_name || "—"}</span>
          <span className="text-sm text-slate-500">Tokens: {cmp.input_tokens ?? "—"} in / {cmp.output_tokens ?? "—"} out</span>
          <span className="text-sm text-slate-500">Retries: {cmp.retry_count}</span>
        </div>
        {cmp.status === "FAILED" && (
          <div className="mt-3 space-y-2">
            <ErrorMessage message={`Comparison failed: ${cmp.error_message}. Uploaded versions are preserved.`} />
            {user.role === "DESIGNER" && (
              <button onClick={retry} disabled={retrying} className="btn-primary"><RefreshCw className={`h-4 w-4 ${retrying ? "animate-spin" : ""}`} /> {retrying ? "Retrying…" : "Retry comparison"}</button>
            )}
            <ErrorMessage message={retryError} />
          </div>
        )}
        {cmp.status === "PROCESSING" && <p className="mt-3 text-sm text-slate-500">Processing… refresh in a moment.</p>}
      </div>

      <h2 className="mb-3 text-sm font-semibold text-slate-800">Detected changes ({cmp.changes.length})</h2>
      {cmp.status === "COMPLETED" && cmp.changes.length === 0 && (
        <div className="card"><EmptyState title="No differences found" description="The AI reported no changes between these two versions." /></div>
      )}
      <div className="space-y-4">
        {cmp.changes.map((change) => (
          <div key={change.id} className="card p-5"><ChangeDetails change={change} /></div>
        ))}
      </div>
    </>
  );
}
