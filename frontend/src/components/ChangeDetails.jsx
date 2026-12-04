import StatusBadge, { Tag } from "./StatusBadge.jsx";
import { AlertTriangle, ShieldCheck } from "lucide-react";

function ValueBox({ title, value, evidence, tone }) {
  return (
    <div className={`rounded-md border p-3 ${tone === "old" ? "border-slate-200 bg-slate-50" : "border-blue-200 bg-blue-50/40"}`}>
      <div className="label">{title}</div>
      <div className="text-sm font-medium text-slate-900">{value || <span className="italic text-slate-400">— not present —</span>}</div>
      <div className="mt-2 label">Evidence</div>
      <blockquote className="border-l-2 border-slate-300 pl-2 text-xs text-slate-600">{evidence || <span className="italic text-slate-400">none</span>}</blockquote>
    </div>
  );
}

/** Reusable change card: side-by-side values, evidence, departmental impacts, decision history. */
export default function ChangeDetails({ change, compact = false }) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-base font-semibold text-slate-900">{change.field_name}</div>
          <div className="text-xs text-slate-500">{change.project_name} · v{change.old_version} → v{change.new_version} · change #{change.id}</div>
        </div>
        <div className="flex items-center gap-2">
          {change.evidence_verified
            ? <Tag tone="slate"><ShieldCheck className="mr-1 inline h-3 w-3" />evidence verified</Tag>
            : <Tag tone="red"><AlertTriangle className="mr-1 inline h-3 w-3" />unverified evidence</Tag>}
          <StatusBadge status={change.status} />
        </div>
      </div>
      {!change.evidence_verified && (
        <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          The quoted evidence was not found in the uploaded documents ({change.verification_note}). This change cannot be approved.
        </div>
      )}
      <div className="grid gap-3 sm:grid-cols-2">
        <ValueBox title="Old value" value={change.old_value} evidence={change.old_evidence} tone="old" />
        <ValueBox title="New value" value={change.new_value} evidence={change.new_evidence} tone="new" />
      </div>
      {change.suggested_action && (
        <div className="text-sm"><span className="font-medium text-slate-700">Suggested action: </span><span className="text-slate-600">{change.suggested_action}</span></div>
      )}
      <div>
        <div className="label">Affected departments</div>
        {change.impacts.length === 0 && <p className="text-xs text-slate-400">No departmental impact identified.</p>}
        <ul className="space-y-2">
          {change.impacts.map((impact) => (
            <li key={impact.id} className="rounded-md border border-slate-200 p-3 text-sm">
              <div className="mb-1 flex flex-wrap items-center gap-2">
                <span className="font-semibold text-slate-800">{impact.department}</span>
                {impact.is_inferred && <Tag tone="purple">inferred</Tag>}
                {impact.is_uncertain && <Tag tone="amber">uncertain</Tag>}
              </div>
              <p className="text-slate-600">{impact.impact_description}</p>
              {impact.suggested_action && <p className="mt-1 text-xs text-slate-500"><span className="font-medium">Action:</span> {impact.suggested_action}</p>}
            </li>
          ))}
        </ul>
      </div>
      {!compact && change.decision && (
        <div className="rounded-md border border-slate-200 bg-slate-50 p-3 text-sm">
          <div className="label">Decision history</div>
          <div className="flex items-center gap-2"><StatusBadge status={change.decision.decision} /><span className="text-slate-700">by {change.decision.reviewed_by_name}</span>
            <span className="text-xs text-slate-400">{new Date(change.decision.created_at).toLocaleString()}</span></div>
          <p className="mt-1 text-slate-600">“{change.decision.comment}”</p>
        </div>
      )}
    </div>
  );
}
