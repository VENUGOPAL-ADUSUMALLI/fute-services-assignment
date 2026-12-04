import { useState } from "react";
import { Upload } from "lucide-react";
import { projectsApi } from "../api/endpoints.js";
import { errorMessage } from "../api/client.js";
import ErrorMessage from "./ErrorMessage.jsx";

export default function DocumentUpload({ projectId, onUploaded }) {
  const [file, setFile] = useState(null);
  const [versionNumber, setVersionNumber] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    if (!file) { setError("Choose a .txt or .pdf file first."); return; }
    setBusy(true); setError("");
    try {
      const doc = await projectsApi.upload(projectId, file, versionNumber || undefined);
      setFile(null); setVersionNumber(""); e.target.reset();
      onUploaded?.(doc);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <div>
        <label className="label">Project brief (.txt or text-based .pdf, max 2 MB)</label>
        <input type="file" accept=".txt,.pdf" onChange={(e) => setFile(e.target.files[0] || null)}
               className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-md file:border-0 file:bg-slate-100 file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-slate-700 hover:file:bg-slate-200" />
      </div>
      <div className="flex items-end gap-3">
        <div className="w-40">
          <label className="label">Version (optional)</label>
          <input type="number" min="1" value={versionNumber} onChange={(e) => setVersionNumber(e.target.value)} placeholder="auto" className="input" />
        </div>
        <button type="submit" disabled={busy} className="btn-primary"><Upload className="h-4 w-4" /> {busy ? "Uploading…" : "Upload version"}</button>
      </div>
      <ErrorMessage message={error} />
    </form>
  );
}
